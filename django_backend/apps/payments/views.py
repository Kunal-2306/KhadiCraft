import hmac
import hashlib
import json
import uuid
import secrets
import requests
from django.conf import settings
from django.utils import timezone
from django.core.cache import cache
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import serializers

from apps.utils import (
    success_response, error_response,
    generate_otp, hash_otp, verify_otp_hash, otp_expires_at, send_otp_email,
)
from apps.permissions import IsAdminOrStaff
from apps.orders.models import Order
from .models import Payment, WebhookDelivery

# ── Checkout OTP cache-key helpers ────────────────────────────────────────────

def _co_hash_key(uid):      return f"checkout_otp_hash:{uid}"
def _co_exp_key(uid):       return f"checkout_otp_exp:{uid}"
def _co_ts_key(uid):        return f"checkout_otp_ts:{uid}"
def _co_rate_key(uid):      return f"checkout_otp_rate:{uid}"
def _co_attempts_key(uid):  return f"checkout_otp_attempts:{uid}"

CO_COOLDOWN    = 60       # seconds between resends
CO_RATE_MAX    = 5        # max sends per hour
CO_RATE_WINDOW = 3600
CO_MAX_ATTEMPTS = 5
CO_LOCKOUT      = 300     # 5-minute lockout
CO_TOKEN_TTL    = 900     # checkout token valid 15 minutes


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            'id', 'payment_reference', 'payment_method', 'amount',
            'status', 'gateway_order_id', 'gateway_payment_id',
            'paid_at', 'created_at', 'updated_at',
        ]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _youpi_admin_headers():
    """Headers for YouPI admin API calls (uses ADMIN_API_TOKEN from secrets)."""
    import os
    secrets_path = settings.BASE_DIR.parent / 'youpi-pg' / 'YouPI-PG-main' / 'data' / '.secrets' / 'admin_api_token'
    try:
        token = secrets_path.read_text().strip()
    except Exception:
        token = ''
    return {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}


def _youpi_merchant_headers():
    """Headers for YouPI merchant API calls."""
    return {
        'Content-Type': 'application/json',
        'X-Merchant-Key': getattr(settings, 'YOUPI_MERCHANT_API_KEY', ''),
        'X-Merchant-Id': getattr(settings, 'YOUPI_MERCHANT_ID', ''),
    }


# ── Checkout Email OTP ────────────────────────────────────────────────────────

class CheckoutOtpSendView(APIView):
    """
    Sends a Brevo email OTP to the authenticated customer before UPI checkout.
    Reuses the existing generate_otp / hash_otp / send_otp_email infrastructure.
    OTP is stored in Django cache (not on the User model — that's for account OTPs).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        uid = request.user.id

        # Rate limit: 5 per hour
        rate = cache.get(_co_rate_key(uid), 0)
        if rate >= CO_RATE_MAX:
            return error_response('Too many OTP requests. Please wait an hour.', status=429)

        # Resend cooldown
        sent_ts = cache.get(_co_ts_key(uid))
        if sent_ts:
            elapsed = timezone.now().timestamp() - sent_ts
            remaining = int(CO_COOLDOWN - elapsed)
            if remaining > 0:
                return error_response(
                    f'Please wait {remaining} seconds before requesting a new OTP.', status=429
                )

        otp = generate_otp()
        otp_hash = hash_otp(otp)
        expires = otp_expires_at()

        cache.set(_co_hash_key(uid), otp_hash,  timeout=310)   # slightly > 5 min
        cache.set(_co_exp_key(uid),  expires.timestamp(), timeout=310)
        cache.set(_co_ts_key(uid),   timezone.now().timestamp(), timeout=CO_COOLDOWN + 5)
        cache.set(_co_rate_key(uid), rate + 1,  timeout=CO_RATE_WINDOW)
        cache.delete(_co_attempts_key(uid))   # reset attempt counter on fresh OTP

        delivered = send_otp_email(request.user, otp, 'checkout')
        if not delivered:
            return error_response('Failed to send OTP email. Please try again.', status=502)

        resp_data = {'message': 'OTP sent to your email. Valid for 5 minutes.'}
        # Expose OTP in DEBUG only — never in production
        if getattr(settings, 'DEBUG', False):
            resp_data['debug_otp'] = otp

        return success_response(resp_data)


class CheckoutOtpVerifyView(APIView):
    """
    Verifies the checkout email OTP. On success returns a short-lived checkout_token
    (15 min TTL) that the frontend can use to prove email verification happened.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        otp_input = str(request.data.get('otp', '')).strip()
        if not otp_input or len(otp_input) != 6:
            return error_response('A 6-digit OTP is required.', status=422)

        uid = request.user.id

        # Lockout check
        attempts = cache.get(_co_attempts_key(uid), 0)
        if attempts >= CO_MAX_ATTEMPTS:
            return error_response(
                'Too many incorrect attempts. Please request a new OTP.', status=429
            )

        stored_hash = cache.get(_co_hash_key(uid))
        expires_ts  = cache.get(_co_exp_key(uid))

        if not stored_hash or expires_ts is None:
            return error_response('No OTP found. Please request a new one.', status=400)

        if timezone.now().timestamp() > expires_ts:
            cache.delete(_co_hash_key(uid))
            cache.delete(_co_exp_key(uid))
            return error_response('OTP has expired. Please request a new one.', status=400)

        if not verify_otp_hash(otp_input, stored_hash):
            new_attempts = attempts + 1
            cache.set(_co_attempts_key(uid), new_attempts, timeout=CO_LOCKOUT)
            remaining = max(0, CO_MAX_ATTEMPTS - new_attempts)
            if remaining == 0:
                return error_response(
                    'Too many incorrect attempts. Please request a new OTP.', status=429
                )
            return error_response(
                f'Incorrect OTP. {remaining} attempt{"s" if remaining != 1 else ""} remaining.',
                status=400,
            )

        # Success — clear OTP keys and issue checkout token
        cache.delete(_co_hash_key(uid))
        cache.delete(_co_exp_key(uid))
        cache.delete(_co_attempts_key(uid))

        token = secrets.token_urlsafe(32)
        cache.set(f"checkout_token:{token}", uid, timeout=CO_TOKEN_TTL)

        return success_response({'checkout_token': token}, 'Email verified.')


class YoupiQrView(APIView):
    """
    Proxies the UPI QR SVG from YOUPI's checkout portal.
    The merchant API key never reaches the browser.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        youpi_url = getattr(settings, 'YOUPI_API_URL', '')
        # QR lives on the checkout portal (port 7000), not the core API (6100)
        checkout_portal_url = getattr(
            settings, 'YOUPI_CHECKOUT_URL',
            youpi_url.replace(':6100', ':7000') if youpi_url else 'http://localhost:7000'
        )

        try:
            resp = requests.get(
                f"{checkout_portal_url}/checkout/{session_id}/qr.svg",
                timeout=8,
            )
            if resp.status_code == 200:
                return HttpResponse(
                    resp.content,
                    content_type='image/svg+xml',
                    status=200,
                )
            return error_response('QR not available yet.', status=resp.status_code)
        except requests.exceptions.ConnectionError:
            return error_response('Payment service is offline.', status=503)
        except Exception as e:
            return error_response(f'Could not fetch QR: {str(e)}', status=502)


class YoupiSubmitUtrView(APIView):
    """
    Customer submits their UPI transaction reference (UTR) after paying.
    Records the UTR on the Payment record. Order stays pending admin verification.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_number = request.data.get('order_number', '').strip()
        utr          = request.data.get('utr', '').strip()

        if not order_number:
            return error_response('order_number is required.', status=400)
        if not utr:
            return error_response('UTR / transaction reference is required.', status=400)

        try:
            order = Order.objects.get(order_number=order_number, user=request.user)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        payment = Payment.objects.filter(
            order=order, payment_method='youpi_upi'
        ).order_by('-created_at').first()

        if not payment:
            return error_response('No payment record found for this order.', status=404)

        payment.gateway_payment_id = utr
        payment.gateway_response = {
            **payment.gateway_response,
            'utr_submitted_by_customer': utr,
            'submitted_at': timezone.now().isoformat(),
        }
        payment.save(update_fields=['gateway_payment_id', 'gateway_response', 'updated_at'])

        return success_response({'order_number': order_number}, 'UTR submitted. Awaiting admin verification.')


# ── Razorpay ──────────────────────────────────────────────────────────────────

class CreateRazorpayOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_id = request.data.get('order_id')
        try:
            order = Order.objects.get(id=order_id, user=request.user, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        amount_paise = int(order.total * 100)
        try:
            resp = requests.post(
                'https://api.razorpay.com/v1/orders',
                auth=(settings.RAZORPAY_KEY, settings.RAZORPAY_SECRET),
                json={'amount': amount_paise, 'currency': 'INR', 'receipt': order.order_number},
                timeout=10,
            )
            resp.raise_for_status()
            rzp_order = resp.json()
        except Exception as e:
            return error_response(f'Payment gateway error: {str(e)}', status=502)

        payment = Payment.objects.create(
            order=order, user=request.user,
            payment_reference=str(uuid.uuid4()),
            payment_method='razorpay',
            amount=order.total,
            gateway_order_id=rzp_order['id'],
        )
        return success_response({
            'razorpay_order_id': rzp_order['id'],
            'razorpay_key': settings.RAZORPAY_KEY,
            'amount': amount_paise, 'currency': 'INR',
            'order_number': order.order_number,
            'payment_id': payment.id,
        })


class VerifyPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        razorpay_order_id  = request.data.get('razorpay_order_id')
        razorpay_payment_id = request.data.get('razorpay_payment_id')
        razorpay_signature  = request.data.get('razorpay_signature')

        if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
            return error_response('Missing payment details.', status=422)

        expected = hmac.new(
            settings.RAZORPAY_SECRET.encode(),
            f"{razorpay_order_id}|{razorpay_payment_id}".encode(),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected, razorpay_signature):
            return error_response('Payment verification failed. Invalid signature.', status=400)

        try:
            payment = Payment.objects.get(gateway_order_id=razorpay_order_id, user=request.user)
        except Payment.DoesNotExist:
            return error_response('Payment record not found.', status=404)

        payment.gateway_payment_id = razorpay_payment_id
        payment.status = 'paid'
        payment.paid_at = timezone.now()
        payment.gateway_response = request.data
        payment.save()

        if payment.order:
            payment.order.payment_status = 'paid'
            payment.order.payment_id = razorpay_payment_id
            payment.order.paid_at = timezone.now()
            payment.order.status = 'confirmed'
            payment.order.save(update_fields=['payment_status', 'payment_id', 'paid_at', 'status', 'updated_at'])

        return success_response({'payment': PaymentSerializer(payment).data}, 'Payment verified successfully.')


class PaymentHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payments = Payment.objects.filter(user=request.user)
        return success_response({'payments': PaymentSerializer(payments, many=True).data})


# ── YouPI-PG ──────────────────────────────────────────────────────────────────

class YoupiConfigView(APIView):
    """
    GET  — returns current YouPI UPI VPA configuration (admin only).
    POST — adds/updates a UPI VPA via YouPI admin API (admin only).
    """
    permission_classes = [IsAuthenticated, IsAdminOrStaff]

    def get(self, request):
        youpi_api_url = getattr(settings, 'YOUPI_API_URL', 'http://localhost:6100')
        try:
            resp = requests.get(
                f"{youpi_api_url}/api/v1/admin/upi-accounts",
                headers=_youpi_admin_headers(),
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            return success_response({'accounts': data.get('accounts', [])})
        except Exception as e:
            return error_response(f'Could not reach YouPI: {str(e)}', status=502)

    def post(self, request):
        upi_id    = request.data.get('upi_id', '').strip()
        payee_name = request.data.get('payee_name', 'KhadiCraft by Goldy').strip()

        if not upi_id:
            return error_response('upi_id is required.', status=400)

        youpi_api_url = getattr(settings, 'YOUPI_API_URL', 'http://localhost:6100')

        # Add the new VPA
        try:
            resp = requests.post(
                f"{youpi_api_url}/api/v1/admin/upi-accounts",
                headers=_youpi_admin_headers(),
                json={'upiId': upi_id, 'payeeName': payee_name, 'isActive': True},
                timeout=10,
            )
            if resp.status_code not in (200, 201):
                return error_response(resp.json().get('error', 'Failed to add UPI ID.'), status=resp.status_code)
            account = resp.json().get('account', {})
        except Exception as e:
            return error_response(f'Could not reach YouPI: {str(e)}', status=502)

        # Activate it
        try:
            requests.post(
                f"{youpi_api_url}/api/v1/admin/upi-accounts/{account.get('id')}/activate",
                headers=_youpi_admin_headers(),
                timeout=10,
            )
        except Exception:
            pass

        return success_response({'account': account}, 'UPI ID configured successfully.')


class CreateYoupiSessionView(APIView):
    """
    Server-side session creation for YouPI-PG MANUAL_UPI flow.
    The YOUPI_MERCHANT_API_KEY is never sent to the browser — this view
    calls YouPI server-to-server and returns only the checkout URL.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_id = request.data.get('order_id')
        try:
            order = Order.objects.get(id=order_id, user=request.user, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        youpi_api_url = getattr(settings, 'YOUPI_API_URL', '')
        merchant_key  = getattr(settings, 'YOUPI_MERCHANT_API_KEY', '')
        merchant_id   = getattr(settings, 'YOUPI_MERCHANT_ID', '')
        return_url    = getattr(settings, 'CUSTOMER_RETURN_URL', 'http://localhost:3000')

        if not youpi_api_url or not merchant_key:
            return error_response('YouPI-PG is not configured on this server.', status=503)

        # Idempotency key: stable per order so retries reuse the same session
        idempotency_key = f"kc-{order.order_number}"

        try:
            resp = requests.post(
                f"{youpi_api_url}/api/v1/payments",
                headers={
                    'Content-Type':   'application/json',
                    'X-Merchant-Key': merchant_key,
                    'X-Merchant-Id':  merchant_id,
                    'Idempotency-Key': idempotency_key,
                },
                json={
                    'orderId':   str(order.order_number),
                    'amount':    str(order.total),
                    'currency':  'INR',
                    'method':    'MANUAL_UPI',
                    'returnUrl': f"{return_url}/order-pending/{order.order_number}",
                    'customer': {
                        'name':  getattr(request.user, 'name', '') or request.user.email,
                        'email': request.user.email,
                    },
                },
                timeout=10,
            )
        except requests.exceptions.ConnectionError:
            return error_response('YouPI payment service is offline. Please try again later.', status=503)
        except Exception as e:
            return error_response(f'YouPI gateway error: {str(e)}', status=502)

        if not resp.ok:
            err = resp.json() if resp.content else {}
            msg = err.get('error') or err.get('message') or f'YouPI error {resp.status_code}'
            return error_response(msg, status=502)

        data        = resp.json()
        checkout_url = data.get('checkoutUrl') or data.get('checkout_url')
        session_id   = data.get('paymentId') or data.get('sessionId') or data.get('id')

        if not checkout_url:
            return error_response('YouPI did not return a checkout URL.', status=502)

        # Create / update pending Payment record (idempotent)
        Payment.objects.update_or_create(
            payment_reference=idempotency_key,
            defaults={
                'order':          order,
                'user':           request.user,
                'payment_method': 'youpi_upi',
                'amount':         order.total,
                'gateway_order_id': session_id or idempotency_key,
                'status':         'pending',
            }
        )

        return success_response({
            'checkout_url': checkout_url,
            'session_id':   session_id,
            'order_number': order.order_number,
        })


class YoupiPaymentStatusView(APIView):
    """
    Poll YouPI for the current status of a payment session.
    Returns the live status so the frontend can show pending/confirmed.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        youpi_api_url = getattr(settings, 'YOUPI_API_URL', '')
        if not youpi_api_url:
            return error_response('YouPI not configured.', status=503)

        try:
            resp = requests.get(
                f"{youpi_api_url}/api/v1/payments/{session_id}",
                headers=_youpi_merchant_headers(),
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            return error_response(f'Could not fetch payment status: {str(e)}', status=502)

        # Also return our local payment record status
        payment = Payment.objects.filter(gateway_order_id=session_id).first()
        local_status = payment.status if payment else 'pending'

        return success_response({
            'gateway_status': data.get('status'),
            'local_status':   local_status,
            'amount':         data.get('amount'),
            'utr':            data.get('utr'),
            'completed_at':   data.get('completedAt'),
        })


@method_decorator(csrf_exempt, name='dispatch')
class YoupiWebhookView(APIView):
    """
    Receives signed webhook events from YouPI-PG.
    Security: HMAC-SHA256 on raw body + delivery-ID deduplication.
    Only confirms orders on RECONCILED (admin-verified bank statement match).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        raw_body    = request.body
        signature   = request.headers.get('X-Gateway-Signature', '')
        delivery_id = request.headers.get('X-Gateway-Delivery-Id', '')

        # 1. Verify HMAC-SHA256
        webhook_secret = getattr(settings, 'YOUPI_WEBHOOK_SECRET', '')
        if not webhook_secret:
            return error_response('Webhook secret not configured.', status=500)

        expected_sig = 'sha256=' + hmac.new(
            webhook_secret.encode('utf-8'), raw_body, hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(signature, expected_sig):
            return error_response('Invalid signature.', status=401)

        # 2. Deduplicate
        if delivery_id:
            _, created = WebhookDelivery.objects.get_or_create(
                delivery_id=delivery_id, defaults={'source': 'youpi'},
            )
            if not created:
                return success_response({}, 'Already processed.')

        # 3. Parse
        try:
            payload = json.loads(raw_body.decode('utf-8'))
        except json.JSONDecodeError:
            return error_response('Invalid JSON payload.', status=400)

        event              = payload.get('event', '')
        order_number       = payload.get('orderId', '')
        amount             = payload.get('amount', '')
        utr                = payload.get('utr', '')
        settlement_state   = payload.get('settlementState', '')
        gateway_payment_id = payload.get('paymentId') or payload.get('sessionId', '')

        # 4. Handle
        try:
            order = Order.objects.get(order_number=order_number)
        except Order.DoesNotExist:
            return success_response({}, 'Order not found — acknowledged.')

        payment = Payment.objects.filter(
            order=order, payment_method='youpi_upi'
        ).order_by('-created_at').first()

        if event == 'MANUAL_REVIEW':
            # Customer submitted UTR — record it, keep order pending
            if payment:
                payment.gateway_payment_id = gateway_payment_id or utr
                payment.gateway_response = payload
                payment.save(update_fields=['gateway_payment_id', 'gateway_response', 'updated_at'])

        elif event == 'RECONCILED' and settlement_state == 'RECONCILED':
            # Admin reconciled via bank statement — safe to fulfil
            if payment and str(order.total) == str(amount):
                payment.status = 'paid'
                payment.paid_at = timezone.now()
                payment.gateway_payment_id = gateway_payment_id or utr
                payment.gateway_response = payload
                payment.save()

                order.payment_status = 'paid'
                order.payment_id = gateway_payment_id or utr
                order.paid_at = timezone.now()
                order.status = 'confirmed'
                order.save(update_fields=['payment_status', 'payment_id', 'paid_at', 'status', 'updated_at'])

        elif event in ('FAILED', 'EXPIRED', 'CANCELLED'):
            if payment and payment.status == 'pending':
                payment.status = 'failed'
                payment.gateway_response = payload
                payment.save(update_fields=['status', 'gateway_response', 'updated_at'])

        return success_response({'event': event}, 'Webhook received.')


# ── Admin: manual payment verification ────────────────────────────────────────

class AdminVerifyYoupiPaymentView(APIView):
    """
    Merchant manually verifies a YouPI UPI payment after checking bank records.
    POST { order_number, utr } — marks payment paid and order confirmed.
    """
    permission_classes = [IsAuthenticated, IsAdminOrStaff]

    def post(self, request):
        order_number = request.data.get('order_number')
        utr          = request.data.get('utr', '').strip()

        if not order_number:
            return error_response('order_number is required.', status=400)

        try:
            order = Order.objects.get(order_number=order_number)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        payment = Payment.objects.filter(
            order=order, payment_method='youpi_upi'
        ).order_by('-created_at').first()

        if not payment:
            return error_response('No YouPI payment record found for this order.', status=404)

        if payment.status == 'paid':
            return success_response({'payment': PaymentSerializer(payment).data}, 'Already verified.')

        # Mark payment verified
        payment.status = 'paid'
        payment.paid_at = timezone.now()
        if utr:
            payment.gateway_payment_id = utr
        payment.gateway_response = {
            **payment.gateway_response,
            'manually_verified_by': request.user.email,
            'manually_verified_at': timezone.now().isoformat(),
            'utr': utr,
        }
        payment.save()

        # Confirm the order
        order.payment_status = 'paid'
        order.payment_id = utr or payment.gateway_payment_id or ''
        order.paid_at = timezone.now()
        order.status = 'confirmed'
        order.save(update_fields=['payment_status', 'payment_id', 'paid_at', 'status', 'updated_at'])

        return success_response(
            {'payment': PaymentSerializer(payment).data, 'order_status': order.status},
            'Payment verified and order confirmed.'
        )
