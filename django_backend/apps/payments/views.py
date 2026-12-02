import hmac
import hashlib
import io
import json
import logging
import uuid
import secrets
import requests
from decimal import Decimal
from urllib.parse import urlencode

import razorpay
from django.conf import settings
from django.db import transaction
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
from apps.settings.models import Setting
from .models import Payment, RazorpayQRCode, WebhookDelivery
from .razorpay_qr_service import (
    RazorpayQRError,
    close_qr_code,
    create_dynamic_qr,
    process_razorpay_webhook,
    verify_and_sync_qr_status,
    verify_webhook_signature,
)


# ── Checkout OTP cache-key helpers ────────────────────────────────────────────

def _co_hash_key(uid):      return f"checkout_otp_hash:{uid}"
def _co_exp_key(uid):       return f"checkout_otp_exp:{uid}"
def _co_ts_key(uid):        return f"checkout_otp_ts:{uid}"
def _co_rate_key(uid):      return f"checkout_otp_rate:{uid}"
def _co_attempts_key(uid):  return f"checkout_otp_attempts:{uid}"

CO_COOLDOWN     = 60
CO_RATE_MAX     = 5
CO_RATE_WINDOW  = 3600
CO_MAX_ATTEMPTS = 5
CO_LOCKOUT      = 300
CO_TOKEN_TTL    = 900


class PaymentSerializer(serializers.ModelSerializer):
    order_number = serializers.SerializerMethodField()
    customer_name  = serializers.SerializerMethodField()
    customer_email = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            'id', 'payment_reference', 'payment_method', 'amount',
            'status', 'gateway_order_id', 'gateway_payment_id',
            'gateway_response', 'paid_at', 'created_at', 'updated_at',
            'order_number', 'customer_name', 'customer_email',
        ]

    def get_order_number(self, obj):
        return obj.order.order_number if obj.order else None

    def get_customer_name(self, obj):
        return obj.user.name if obj.user else None

    def get_customer_email(self, obj):
        return obj.user.email if obj.user else None


# ── UPI URI builder ───────────────────────────────────────────────────────────

def _build_upi_uri(upi_id: str, payee_name: str, amount: str, order_number: str) -> str:
    """Standard UPI deep-link URI — works with GPay, PhonePe, Paytm, BHIM."""
    params = {
        'pa': upi_id,
        'pn': payee_name,
        'am': amount,
        'cu': 'INR',
        'tn': f'KhadiCraft Order {order_number}',
    }
    return 'upi://pay?' + urlencode(params)


def _generate_qr_svg(data: str, size: int = 240) -> str:
    """Generate a pure-SVG QR code from a string. No external service needed."""
    import qrcode
    import qrcode.image.svg

    factory = qrcode.image.svg.SvgPathImage
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
        image_factory=factory,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color='#1B4332', back_color='white')
    buf = io.BytesIO()
    img.save(buf)
    svg_bytes = buf.getvalue()
    return svg_bytes.decode('utf-8')


# ── Checkout Email OTP ────────────────────────────────────────────────────────

class CheckoutOtpSendView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        uid = request.user.id

        rate = cache.get(_co_rate_key(uid), 0)
        if rate >= CO_RATE_MAX:
            return error_response('Too many OTP requests. Please wait an hour.', status=429)

        sent_ts = cache.get(_co_ts_key(uid))
        if sent_ts:
            elapsed = timezone.now().timestamp() - sent_ts
            remaining = int(CO_COOLDOWN - elapsed)
            if remaining > 0:
                return error_response(
                    f'Please wait {remaining} seconds before requesting a new OTP.', status=429
                )

        otp      = generate_otp()
        otp_hash = hash_otp(otp)
        expires  = otp_expires_at()

        cache.set(_co_hash_key(uid), otp_hash, timeout=310)
        cache.set(_co_exp_key(uid),  expires.timestamp(), timeout=310)
        cache.set(_co_ts_key(uid),   timezone.now().timestamp(), timeout=CO_COOLDOWN + 5)
        cache.set(_co_rate_key(uid), rate + 1, timeout=CO_RATE_WINDOW)
        cache.delete(_co_attempts_key(uid))

        delivered = send_otp_email(request.user, otp, 'checkout')
        if not delivered:
            return error_response('Failed to send OTP email. Please try again.', status=502)

        resp_data = {'message': 'OTP sent to your email. Valid for 5 minutes.'}
        if getattr(settings, 'DEBUG', False):
            resp_data['debug_otp'] = otp

        return success_response(resp_data)


class CheckoutOtpVerifyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        otp_input = str(request.data.get('otp', '')).strip()
        if not otp_input or len(otp_input) != 6:
            return error_response('A 6-digit OTP is required.', status=422)

        uid = request.user.id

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

        cache.delete(_co_hash_key(uid))
        cache.delete(_co_exp_key(uid))
        cache.delete(_co_attempts_key(uid))

        token = secrets.token_urlsafe(32)
        cache.set(f"checkout_token:{token}", uid, timeout=CO_TOKEN_TTL)

        return success_response({'checkout_token': token}, 'Email verified.')


# ── Direct UPI Payment (no YOUPI server required) ─────────────────────────────

class UpiDirectSessionView(APIView):
    """
    Creates the order + payment record and returns a UPI URI + QR SVG.
    Zero dependency on YOUPI — uses merchant UPI ID stored in Settings.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_id = request.data.get('order_id')
        try:
            order = Order.objects.get(id=order_id, user=request.user, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        upi_id    = Setting.get('payment.upi_id', '').strip()
        upi_name  = Setting.get('payment.upi_name', 'KhadiCraft by Goldy').strip()

        if not upi_id:
            return error_response(
                'UPI payments are not configured yet. Please use Cash on Delivery or contact support.',
                status=503,
            )

        amount = str(round(float(order.total), 2))
        upi_uri = _build_upi_uri(upi_id, upi_name, amount, order.order_number)

        try:
            qr_svg = _generate_qr_svg(upi_uri)
        except Exception:
            qr_svg = ''  # non-fatal — frontend shows text fallback

        # Idempotent: one pending payment per order
        ref = f"upi-{order.order_number}"
        payment, _ = Payment.objects.update_or_create(
            payment_reference=ref,
            defaults={
                'order':          order,
                'user':           request.user,
                'payment_method': 'upi_direct',
                'amount':         order.total,
                'status':         'pending',
                'gateway_order_id': order.order_number,
                'gateway_response': {
                    'upi_id':   upi_id,
                    'upi_name': upi_name,
                    'upi_uri':  upi_uri,
                    'created_at': timezone.now().isoformat(),
                },
            },
        )

        return success_response({
            'upi_id':     upi_id,
            'upi_name':   upi_name,
            'upi_uri':    upi_uri,
            'qr_svg':     qr_svg,
            'amount':     amount,
            'order_number': order.order_number,
        })


class UpiSubmitUtrView(APIView):
    """
    Customer submits their UTR after paying.
    Order stays pending — only admin can confirm after bank verification.
    Prevents duplicate UTR across orders (basic fraud check).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_number = request.data.get('order_number', '').strip()
        utr          = request.data.get('utr', '').strip().upper()

        if not order_number:
            return error_response('order_number is required.', status=400)
        if not utr:
            return error_response('UTR / transaction reference is required.', status=400)
        if len(utr) < 6:
            return error_response('UTR must be at least 6 characters.', status=422)

        # Duplicate UTR check across all payments
        if Payment.objects.filter(gateway_payment_id=utr).exists():
            return error_response(
                'This UTR has already been submitted. Contact support if this is an error.',
                status=422,
            )

        try:
            order = Order.objects.get(order_number=order_number, user=request.user)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        payment = Payment.objects.filter(
            order=order, payment_method='upi_direct'
        ).order_by('-created_at').first()

        if not payment:
            # Also check legacy youpi_upi method
            payment = Payment.objects.filter(
                order=order, payment_method='youpi_upi'
            ).order_by('-created_at').first()

        if not payment:
            return error_response('No UPI payment record found for this order.', status=404)

        if payment.status == 'paid':
            return error_response('This payment is already verified.', status=400)

        payment.gateway_payment_id = utr
        payment.gateway_response = {
            **payment.gateway_response,
            'utr_submitted_by_customer': utr,
            'submitted_at': timezone.now().isoformat(),
        }
        payment.save(update_fields=['gateway_payment_id', 'gateway_response', 'updated_at'])

        return success_response(
            {'order_number': order_number},
            'UTR submitted successfully. Your order will be confirmed after bank verification.'
        )


class UpiConfigView(APIView):
    """
    GET  — returns current merchant UPI configuration (admin only).
    POST — updates UPI ID and payee name in Settings (admin only).
    """
    permission_classes = [IsAuthenticated, IsAdminOrStaff]

    def get(self, request):
        return success_response({
            'upi_id':   Setting.get('payment.upi_id', ''),
            'upi_name': Setting.get('payment.upi_name', 'KhadiCraft by Goldy'),
        })

    def post(self, request):
        upi_id   = request.data.get('upi_id', '').strip()
        upi_name = request.data.get('upi_name', '').strip() or 'KhadiCraft by Goldy'

        if not upi_id:
            return error_response('upi_id is required.', status=400)
        if '@' not in upi_id:
            return error_response('UPI ID must contain @ (e.g. name@ybl)', status=422)

        Setting.set('payment.upi_id',   upi_id)
        Setting.set('payment.upi_name', upi_name)

        return success_response(
            {'upi_id': upi_id, 'upi_name': upi_name},
            'UPI configuration saved.'
        )


class UpiPendingPaymentsView(APIView):
    """
    Admin: list all pending UPI payments awaiting bank verification.
    """
    permission_classes = [IsAuthenticated, IsAdminOrStaff]

    def get(self, request):
        payments = Payment.objects.filter(
            payment_method__in=['upi_direct', 'youpi_upi'],
        ).select_related('order', 'user').order_by('-created_at')

        status_filter = request.query_params.get('status')
        if status_filter:
            payments = payments.filter(status=status_filter)

        return success_response({
            'payments': PaymentSerializer(payments, many=True).data
        })


class AdminVerifyUpiPaymentView(APIView):
    """
    Admin manually verifies a UPI payment after checking bank records.
    POST { order_number, utr, action } — action: 'approve' | 'reject'
    Never auto-approves — always requires explicit admin decision.
    """
    permission_classes = [IsAuthenticated, IsAdminOrStaff]

    def post(self, request):
        order_number = request.data.get('order_number', '').strip()
        utr          = request.data.get('utr', '').strip()
        action       = request.data.get('action', 'approve')  # 'approve' | 'reject'

        if not order_number:
            return error_response('order_number is required.', status=400)
        if action not in ('approve', 'reject'):
            return error_response("action must be 'approve' or 'reject'.", status=422)

        try:
            order = Order.objects.get(order_number=order_number)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        payment = Payment.objects.filter(
            order=order,
            payment_method__in=['upi_direct', 'youpi_upi'],
        ).order_by('-created_at').first()

        if not payment:
            return error_response('No UPI payment record found for this order.', status=404)

        if payment.status == 'paid' and action == 'approve':
            return success_response(
                {'payment': PaymentSerializer(payment).data}, 'Already verified.'
            )

        audit = {
            'action':      action,
            'verified_by': request.user.email,
            'verified_at': timezone.now().isoformat(),
            'utr':         utr or payment.gateway_payment_id or '',
        }

        if action == 'approve':
            payment.status = 'paid'
            payment.paid_at = timezone.now()
            if utr:
                payment.gateway_payment_id = utr
            payment.gateway_response = {**payment.gateway_response, **audit}
            payment.save()

            order.payment_status = 'paid'
            order.payment_id     = utr or payment.gateway_payment_id or ''
            order.paid_at        = timezone.now()
            order.status         = 'confirmed'
            order.save(update_fields=[
                'payment_status', 'payment_id', 'paid_at', 'status', 'updated_at'
            ])
            msg = 'Payment approved and order confirmed.'

        else:  # reject
            payment.status = 'failed'
            payment.gateway_response = {**payment.gateway_response, **audit}
            payment.save(update_fields=['status', 'gateway_response', 'updated_at'])
            msg = 'Payment rejected.'

        return success_response(
            {'payment': PaymentSerializer(payment).data, 'order_status': order.status},
            msg,
        )


# ── Razorpay ──────────────────────────────────────────────────────────────────

logger = logging.getLogger(__name__)


def _get_razorpay_client():
    """Return an authenticated Razorpay SDK client and public key ID, or (None, None)."""
    key_id = (getattr(settings, 'RAZORPAY_KEY_ID', '') or getattr(settings, 'RAZORPAY_KEY', '') or '').strip()
    key_secret = (getattr(settings, 'RAZORPAY_KEY_SECRET', '') or getattr(settings, 'RAZORPAY_SECRET', '') or '').strip()
    if not key_id or not key_secret:
        return None, None
    return razorpay.Client(auth=(key_id, key_secret)), key_id


def _get_user_order(user, order_id=None, order_number=None):
    """Fetch a non-deleted order owned by user by ID or order_number."""
    qs = Order.objects.filter(user=user, deleted_at__isnull=True)
    if order_id is not None and str(order_id).isdigit():
        return qs.get(id=int(order_id))
    if order_number:
        return qs.get(order_number=str(order_number).strip())
    raise Order.DoesNotExist()


class CreateRazorpayOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_id = request.data.get('order_id')
        order_number = request.data.get('order_number')
        currency = str(request.data.get('currency') or 'INR').strip().upper()

        if currency != 'INR':
            return error_response('Only INR currency is supported.', status=422)

        try:
            order = _get_user_order(request.user, order_id=order_id, order_number=order_number)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        if order.payment_status == 'paid':
            return error_response('Order is already paid.', status=400)
        if order.status == 'cancelled':
            return error_response('Cannot pay for a cancelled order.', status=400)

        client, key_id = _get_razorpay_client()
        if not client:
            logger.error('Razorpay credentials are not configured on the server.')
            return error_response('Razorpay payment gateway is not configured.', status=503)

        # Always compute amount from authoritative server-side order.total
        amount_paise = int((Decimal(str(order.total)) * 100).quantize(Decimal('1')))
        if amount_paise <= 0:
            return error_response('Order total must be greater than zero.', status=400)

        try:
            rzp_order = client.order.create({
                'amount': amount_paise,
                'currency': currency,
                'receipt': order.order_number,
                'payment_capture': 1,
                'notes': {
                    'order_id': str(order.id),
                    'order_number': order.order_number,
                },
            })
        except Exception as exc:
            logger.exception('Razorpay order creation failed for order=%s: %s', order.order_number, type(exc).__name__)
            return error_response('Payment gateway error while creating order. Please try again.', status=502)

        payment = Payment.objects.create(
            order=order,
            user=request.user,
            payment_reference=str(uuid.uuid4()),
            payment_method='razorpay',
            amount=order.total,
            status='pending',
            gateway_order_id=rzp_order['id'],
            gateway_response={'currency': currency, 'amount_paise': amount_paise},
        )
        return success_response({
            'razorpay_order_id': rzp_order['id'],
            'razorpay_key_id':   key_id,
            'razorpay_key':      key_id,
            'amount':            amount_paise,
            'currency':          currency,
            'order_id':          order.id,
            'order_number':      order.order_number,
            'payment_id':        payment.id,
        })


class VerifyPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        razorpay_order_id   = (request.data.get('razorpay_order_id') or '').strip()
        razorpay_payment_id = (request.data.get('razorpay_payment_id') or '').strip()
        razorpay_signature  = (request.data.get('razorpay_signature') or '').strip()

        if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
            return error_response('Missing payment details.', status=422)

        client, _ = _get_razorpay_client()
        if not client:
            logger.error('Razorpay credentials are not configured during payment verification.')
            return error_response('Razorpay payment gateway is not configured.', status=503)

        with transaction.atomic():
            try:
                payment = Payment.objects.select_for_update().get(
                    gateway_order_id=razorpay_order_id, user=request.user
                )
            except Payment.DoesNotExist:
                return error_response('Payment record not found.', status=404)

            order = None
            if payment.order_id:
                order = Order.objects.select_for_update().filter(
                    id=payment.order_id, user=request.user, deleted_at__isnull=True
                ).first()

            # Prevent duplicate payment processing
            if payment.status == 'paid':
                if payment.gateway_payment_id == razorpay_payment_id:
                    return success_response(
                        {
                            'payment': PaymentSerializer(payment).data,
                            'order_number': order.order_number if order else None,
                            'already_verified': True,
                        },
                        'Payment already verified.',
                    )
                return error_response('Payment has already been processed for this order.', status=409)

            if order and order.payment_status == 'paid':
                return error_response('Order is already paid.', status=409)

            # Verify signature using official Razorpay SDK (HMAC SHA256)
            try:
                client.utility.verify_payment_signature({
                    'razorpay_order_id':   razorpay_order_id,
                    'razorpay_payment_id': razorpay_payment_id,
                    'razorpay_signature':  razorpay_signature,
                })
            except razorpay.errors.SignatureVerificationError:
                logger.warning(
                    'Invalid Razorpay signature for gateway_order_id=%s user_id=%s',
                    razorpay_order_id,
                    request.user.id,
                )
                payment.gateway_payment_id = razorpay_payment_id
                payment.status = 'failed'
                payment.gateway_response = {
                    **(payment.gateway_response or {}),
                    'verification_error': 'Invalid signature',
                    'failed_at': timezone.now().isoformat(),
                }
                payment.save(update_fields=['gateway_payment_id', 'status', 'gateway_response', 'updated_at'])
                if order and order.payment_status != 'paid':
                    order.payment_status = 'failed'
                    order.save(update_fields=['payment_status', 'updated_at'])
                return error_response('Payment verification failed. Invalid signature.', status=400)

            now = timezone.now()
            payment.gateway_payment_id = razorpay_payment_id
            payment.status = 'paid'
            payment.paid_at = now
            payment.gateway_response = {
                **(payment.gateway_response or {}),
                'razorpay_order_id':   razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
                'verified_at':         now.isoformat(),
            }
            payment.save(update_fields=[
                'gateway_payment_id', 'status', 'paid_at', 'gateway_response', 'updated_at'
            ])

            if order:
                order.payment_status = 'paid'
                order.payment_id     = razorpay_payment_id
                order.paid_at        = now
                if order.status == 'pending':
                    order.status = 'confirmed'
                order.save(update_fields=[
                    'payment_status', 'payment_id', 'paid_at', 'status', 'updated_at'
                ])

        return success_response(
            {
                'payment': PaymentSerializer(payment).data,
                'order_number': order.order_number if order else None,
            },
            'Payment verified successfully.',
        )


class MarkPaymentFailedView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        razorpay_order_id = (request.data.get('razorpay_order_id') or '').strip()
        razorpay_payment_id = (request.data.get('razorpay_payment_id') or '').strip()
        reason = str(request.data.get('reason') or 'Payment failed or cancelled by user.').strip()[:500]

        if not razorpay_order_id:
            return error_response('razorpay_order_id is required.', status=422)

        with transaction.atomic():
            try:
                payment = Payment.objects.select_for_update().get(
                    gateway_order_id=razorpay_order_id, user=request.user
                )
            except Payment.DoesNotExist:
                return error_response('Payment record not found.', status=404)

            if payment.status == 'paid':
                return success_response(
                    {'payment': PaymentSerializer(payment).data},
                    'Payment is already marked as paid.',
                )

            payment.status = 'failed'
            if razorpay_payment_id:
                payment.gateway_payment_id = razorpay_payment_id
            payment.gateway_response = {
                **(payment.gateway_response or {}),
                'failure_reason': reason,
                'failed_at': timezone.now().isoformat(),
            }
            payment.save(update_fields=['status', 'gateway_payment_id', 'gateway_response', 'updated_at'])

            if payment.order_id:
                order = Order.objects.select_for_update().filter(
                    id=payment.order_id, user=request.user, deleted_at__isnull=True
                ).first()
                if order and order.payment_status != 'paid':
                    order.payment_status = 'failed'
                    order.save(update_fields=['payment_status', 'updated_at'])

        return success_response(
            {'payment': PaymentSerializer(payment).data},
            'Payment failure recorded.',
        )


class PaymentStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_ref):
        try:
            if str(order_ref).isdigit():
                order = _get_user_order(request.user, order_id=order_ref)
            else:
                order = _get_user_order(request.user, order_number=order_ref)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        latest_payment = Payment.objects.filter(
            order=order, user=request.user
        ).order_by('-created_at').first()

        # Normalize status: paid | failed | pending
        raw_status = order.payment_status or (latest_payment.status if latest_payment else 'pending')
        if raw_status == 'paid':
            normalized_status = 'paid'
        elif raw_status == 'failed':
            normalized_status = 'failed'
        else:
            normalized_status = 'pending'

        return success_response({
            'order_id':       order.id,
            'order_number':   order.order_number,
            'order_status':   order.status,
            'payment_status': normalized_status,
            'payment_method': order.payment_method,
            'amount':         float(order.total),
            'currency':       'INR',
            'payment_id':     order.payment_id,
            'paid_at':        order.paid_at.isoformat() if order.paid_at else None,
            'payment':        PaymentSerializer(latest_payment).data if latest_payment else None,
        })


class PaymentHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payments = Payment.objects.filter(user=request.user)
        return success_response({'payments': PaymentSerializer(payments, many=True).data})


# ── Razorpay Dynamic QR Code ──────────────────────────────────────────────────

def _serialize_qr_response(qr_record: RazorpayQRCode) -> dict:
    now = timezone.now()
    expires_in = 0
    if qr_record.close_by and qr_record.close_by > now:
        expires_in = int((qr_record.close_by - now).total_seconds())
    return {
        'qr_id': qr_record.qr_id,
        'image_url': qr_record.image_url,
        'order_id': qr_record.order_id,
        'order_number': qr_record.order.order_number,
        'amount': float(qr_record.order.total),
        'amount_paise': qr_record.payment_amount,
        'currency': qr_record.currency,
        'status': qr_record.status,
        'payment_status': qr_record.order.payment_status,
        'order_status': qr_record.order.status,
        'close_by': qr_record.close_by.isoformat() if qr_record.close_by else None,
        'expires_in_seconds': expires_in,
        'razorpay_payment_id': qr_record.razorpay_payment_id,
        'failure_reason': qr_record.failure_reason,
    }


class CreateRazorpayQRView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_id = request.data.get('order_id')
        order_number = (request.data.get('order_number') or '').strip()

        try:
            if order_id:
                order = Order.objects.get(id=order_id, user=request.user, deleted_at__isnull=True)
            elif order_number:
                order = Order.objects.get(order_number=order_number, user=request.user, deleted_at__isnull=True)
            else:
                return error_response('order_id or order_number is required.', status=400)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        try:
            qr_record = create_dynamic_qr(order, request.user)
        except RazorpayQRError as exc:
            return error_response(exc.message, status=exc.status_code)

        return success_response(_serialize_qr_response(qr_record), 'Razorpay QR code generated.')


class RazorpayQRStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, qr_id):
        try:
            qr_record = RazorpayQRCode.objects.select_related('order', 'payment').get(
                qr_id=qr_id, user=request.user
            )
        except RazorpayQRCode.DoesNotExist:
            return error_response('QR code session not found.', status=404)

        try:
            qr_record = verify_and_sync_qr_status(qr_record)
        except RazorpayQRError as exc:
            return error_response(exc.message, status=exc.status_code)

        return success_response(_serialize_qr_response(qr_record))


class CancelRazorpayQRView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        qr_id = (request.data.get('qr_id') or '').strip()
        if not qr_id:
            return error_response('qr_id is required.', status=400)

        try:
            qr_record = RazorpayQRCode.objects.select_related('order', 'payment').get(
                qr_id=qr_id, user=request.user
            )
        except RazorpayQRCode.DoesNotExist:
            return error_response('QR code session not found.', status=404)

        try:
            qr_record = close_qr_code(qr_record)
        except RazorpayQRError as exc:
            return error_response(exc.message, status=exc.status_code)

        return success_response(_serialize_qr_response(qr_record), 'QR payment cancelled.')


@method_decorator(csrf_exempt, name='dispatch')
class RazorpayQRWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        signature = request.headers.get('X-Razorpay-Signature', '')
        raw_body = request.body

        if not verify_webhook_signature(raw_body, signature):
            return error_response('Invalid Razorpay webhook signature.', status=400)

        try:
            payload = json.loads(raw_body.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return error_response('Invalid JSON payload.', status=400)

        event_id = request.headers.get('X-Razorpay-Event-Id') or None
        result = process_razorpay_webhook(payload, event_id=event_id)
        return success_response(result, 'Webhook processed.')
