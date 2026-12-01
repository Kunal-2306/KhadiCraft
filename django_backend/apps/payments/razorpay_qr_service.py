import hashlib
import hmac
from datetime import timedelta
from decimal import Decimal

import requests
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.orders.models import Order
from .models import Payment, RazorpayQRCode, WebhookDelivery

RAZORPAY_API_BASE = 'https://api.razorpay.com/v1'
REQUEST_TIMEOUT = 12


class RazorpayQRError(Exception):
    """Raised when Razorpay QR API calls or validation fail."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _get_razorpay_auth() -> tuple[str, str]:
    key_id = getattr(settings, 'RAZORPAY_KEY_ID', '') or getattr(settings, 'RAZORPAY_KEY', '')
    key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '') or getattr(settings, 'RAZORPAY_SECRET', '')
    if not key_id or not key_secret:
        raise RazorpayQRError(
            'Razorpay credentials (RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET) are not configured on the server.',
            status_code=503,
        )
    return key_id, key_secret


def _extract_razorpay_error(resp: requests.Response) -> str:
    try:
        data = resp.json()
        err = data.get('error', {})
        desc = err.get('description') or err.get('reason') or resp.text
        code = err.get('code', '')
        return f"{desc} ({code})".strip() if code else str(desc)
    except Exception:
        return resp.text or f'HTTP {resp.status_code}'


def _razorpay_request(method: str, path: str, json_body: dict | None = None) -> dict:
    auth = _get_razorpay_auth()
    url = f"{RAZORPAY_API_BASE}{path}"
    try:
        resp = requests.request(method, url, auth=auth, json=json_body, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as exc:
        raise RazorpayQRError(f'Unable to reach Razorpay API: {exc}', status_code=502) from exc

    if resp.status_code >= 400:
        detail = _extract_razorpay_error(resp)
        if resp.status_code in (401, 403):
            raise RazorpayQRError(
                f'Razorpay authorization failed ({detail}). Verify your API keys and ensure QR Code API access is enabled on your Razorpay account.',
                status_code=502,
            )
        raise RazorpayQRError(f'Razorpay QR API error: {detail}', status_code=502)

    return resp.json()


def _mark_qr_and_order_paid(qr_id: str, rzp_payment: dict) -> RazorpayQRCode:
    """Atomically verify amount and mark QR code, Payment, and Order as paid."""
    payment_id = rzp_payment.get('id', '')
    paid_amount = int(rzp_payment.get('amount') or 0)
    currency = (rzp_payment.get('currency') or 'INR').upper()

    with transaction.atomic():
        qr_record = RazorpayQRCode.objects.select_for_update().select_related('order', 'payment').get(qr_id=qr_id)

        if qr_record.status == 'paid' and qr_record.order.payment_status == 'paid':
            return qr_record

        if paid_amount != int(qr_record.payment_amount) or currency != qr_record.currency.upper():
            reason = (
                f'Payment amount/currency mismatch: expected {qr_record.payment_amount} {qr_record.currency}, '
                f'received {paid_amount} {currency}.'
            )
            qr_record.status = 'failed'
            qr_record.failure_reason = reason
            qr_record.razorpay_payment_id = payment_id or qr_record.razorpay_payment_id
            qr_record.raw_response = {**qr_record.raw_response, 'mismatch_payment': rzp_payment}
            qr_record.save(update_fields=['status', 'failure_reason', 'razorpay_payment_id', 'raw_response', 'updated_at'])

            if qr_record.payment:
                qr_record.payment.status = 'failed'
                qr_record.payment.gateway_payment_id = payment_id or qr_record.payment.gateway_payment_id
                qr_record.payment.gateway_response = {**qr_record.payment.gateway_response, 'mismatch_payment': rzp_payment}
                qr_record.payment.save(update_fields=['status', 'gateway_payment_id', 'gateway_response', 'updated_at'])
            return qr_record

        now = timezone.now()
        qr_record.status = 'paid'
        qr_record.razorpay_payment_id = payment_id
        qr_record.closed_at = qr_record.closed_at or now
        qr_record.failure_reason = ''
        qr_record.raw_response = {**qr_record.raw_response, 'verified_payment': rzp_payment}
        qr_record.save(update_fields=[
            'status', 'razorpay_payment_id', 'closed_at', 'failure_reason', 'raw_response', 'updated_at'
        ])

        if qr_record.payment:
            qr_record.payment.status = 'paid'
            qr_record.payment.gateway_payment_id = payment_id
            qr_record.payment.paid_at = qr_record.payment.paid_at or now
            qr_record.payment.gateway_response = {**qr_record.payment.gateway_response, 'verified_payment': rzp_payment}
            qr_record.payment.save(update_fields=[
                'status', 'gateway_payment_id', 'paid_at', 'gateway_response', 'updated_at'
            ])

        order = Order.objects.select_for_update().get(pk=qr_record.order_id)
        if order.payment_status != 'paid':
            order.payment_status = 'paid'
            order.payment_id = payment_id
            order.paid_at = order.paid_at or now
            if order.status == 'pending':
                order.status = 'confirmed'
            order.save(update_fields=['payment_status', 'payment_id', 'paid_at', 'status', 'updated_at'])

        return qr_record


def create_dynamic_qr(order: Order, user) -> RazorpayQRCode:
    """Create (or reuse active) single-use Razorpay Dynamic UPI QR Code for an order."""
    if order.payment_status == 'paid':
        raise RazorpayQRError('This order has already been paid.', status_code=400)

    amount_paise = int((Decimal(str(order.total)) * Decimal('100')).quantize(Decimal('1')))
    if amount_paise <= 0:
        raise RazorpayQRError('Order total must be greater than zero.', status_code=422)

    now = timezone.now()
    existing = (
        RazorpayQRCode.objects.filter(
            order=order,
            user=user,
            status='active',
            payment_amount=amount_paise,
        )
        .order_by('-created_at')
        .first()
    )
    if existing and (existing.close_by is None or existing.close_by > now + timedelta(seconds=30)):
        return existing

    # Expire any stale active QRs for this order before creating a fresh one
    for stale in RazorpayQRCode.objects.filter(order=order, status='active'):
        stale.status = 'expired'
        stale.closed_at = now
        stale.save(update_fields=['status', 'closed_at', 'updated_at'])
        if stale.payment and stale.payment.status == 'pending':
            stale.payment.status = 'failed'
            stale.payment.save(update_fields=['status', 'updated_at'])

    expiry_minutes = max(5, int(getattr(settings, 'RAZORPAY_QR_EXPIRY_MINUTES', 15)))
    close_by_dt = now + timedelta(minutes=expiry_minutes)

    payload = {
        'type': 'upi_qr',
        'name': f'KhadiCraft {order.order_number}'[:40],
        'usage': 'single_use',
        'fixed_amount': True,
        'payment_amount': amount_paise,
        'description': f'Payment for KhadiCraft Order {order.order_number}'[:255],
        'close_by': int(close_by_dt.timestamp()),
        'notes': {
            'order_id': str(order.id),
            'order_number': order.order_number,
        },
    }

    rzp_qr = _razorpay_request('POST', '/payments/qr_codes', json_body=payload)
    qr_id = rzp_qr['id']
    rzp_close_by = rzp_qr.get('close_by')
    effective_close_by = (
        timezone.datetime.fromtimestamp(int(rzp_close_by), tz=timezone.utc)
        if rzp_close_by
        else close_by_dt
    )

    with transaction.atomic():
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_reference=f'rzpqr-{qr_id}',
            payment_method='razorpay_qr',
            amount=order.total,
            status='pending',
            gateway_order_id=qr_id,
            gateway_response=rzp_qr,
        )
        qr_record = RazorpayQRCode.objects.create(
            order=order,
            payment=payment,
            user=user,
            qr_id=qr_id,
            payment_amount=int(rzp_qr.get('payment_amount') or amount_paise),
            currency='INR',
            image_url=rzp_qr.get('image_url') or '',
            status='active',
            close_by=effective_close_by,
            raw_response=rzp_qr,
        )

    return qr_record


def verify_and_sync_qr_status(qr_record: RazorpayQRCode) -> RazorpayQRCode:
    """Fetch live QR and payment status from Razorpay and sync local models."""
    if qr_record.status == 'paid' and qr_record.order.payment_status == 'paid':
        return qr_record

    rzp_qr = _razorpay_request('GET', f'/payments/qr_codes/{qr_record.qr_id}')
    payments_resp = _razorpay_request('GET', f'/payments/qr_codes/{qr_record.qr_id}/payments')
    items = payments_resp.get('items') or []

    captured = next((p for p in items if p.get('status') in ('captured', 'authorized')), None)
    if captured:
        return _mark_qr_and_order_paid(qr_record.qr_id, captured)

    failed_payment = next((p for p in items if p.get('status') == 'failed'), None)
    rzp_status = (rzp_qr.get('status') or '').lower()
    close_reason = (rzp_qr.get('close_reason') or '').lower()
    now = timezone.now()

    if failed_payment:
        err_desc = failed_payment.get('error_description') or failed_payment.get('error_reason') or 'Payment failed.'
        qr_record.failure_reason = err_desc
        qr_record.razorpay_payment_id = failed_payment.get('id') or qr_record.razorpay_payment_id

    if rzp_status == 'closed' or (qr_record.close_by and now >= qr_record.close_by):
        if close_reason == 'on_demand':
            new_status = 'cancelled'
        elif close_reason == 'expired' or (qr_record.close_by and now >= qr_record.close_by):
            new_status = 'expired'
        elif failed_payment:
            new_status = 'failed'
        else:
            new_status = 'closed'

        qr_record.status = new_status
        qr_record.closed_at = qr_record.closed_at or now
        qr_record.raw_response = {**qr_record.raw_response, 'latest_qr': rzp_qr}
        qr_record.save(update_fields=[
            'status', 'closed_at', 'failure_reason', 'razorpay_payment_id', 'raw_response', 'updated_at'
        ])
        if qr_record.payment and qr_record.payment.status == 'pending':
            qr_record.payment.status = 'failed'
            qr_record.payment.gateway_response = {**qr_record.payment.gateway_response, 'latest_qr': rzp_qr}
            qr_record.payment.save(update_fields=['status', 'gateway_response', 'updated_at'])
    elif failed_payment:
        qr_record.raw_response = {**qr_record.raw_response, 'latest_payment': failed_payment}
        qr_record.save(update_fields=['failure_reason', 'razorpay_payment_id', 'raw_response', 'updated_at'])

    return qr_record


def close_qr_code(qr_record: RazorpayQRCode) -> RazorpayQRCode:
    """Close an active Razorpay QR code when customer cancels payment."""
    if qr_record.status == 'paid':
        raise RazorpayQRError('Cannot cancel a QR code that has already been paid.', status_code=400)

    if qr_record.status in ('cancelled', 'expired', 'closed'):
        return qr_record

    try:
        rzp_qr = _razorpay_request('POST', f'/payments/qr_codes/{qr_record.qr_id}/close')
    except RazorpayQRError:
        # If Razorpay already closed/expired it, still mark locally cancelled if unpaid
        rzp_qr = {'status': 'closed', 'close_reason': 'on_demand'}

    now = timezone.now()
    qr_record.status = 'cancelled'
    qr_record.closed_at = qr_record.closed_at or now
    qr_record.raw_response = {**qr_record.raw_response, 'closed_response': rzp_qr}
    qr_record.save(update_fields=['status', 'closed_at', 'raw_response', 'updated_at'])

    if qr_record.payment and qr_record.payment.status == 'pending':
        qr_record.payment.status = 'failed'
        qr_record.payment.save(update_fields=['status', 'updated_at'])

    return qr_record


def verify_webhook_signature(raw_body: bytes, signature: str) -> bool:
    secret = getattr(settings, 'RAZORPAY_WEBHOOK_SECRET', '')
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode('utf-8'), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def process_razorpay_webhook(payload: dict, event_id: str | None = None) -> dict:
    """Idempotently process Razorpay QR/payment webhook events."""
    if event_id:
        try:
            with transaction.atomic():
                WebhookDelivery.objects.create(delivery_id=event_id, source='razorpay')
        except IntegrityError:
            return {'duplicate': True, 'processed': False}

    event = payload.get('event', '')
    event_payload = payload.get('payload') or {}
    qr_entity = (event_payload.get('qr_code') or {}).get('entity') or {}
    payment_entity = (event_payload.get('payment') or {}).get('entity') or {}

    qr_id = qr_entity.get('id') or (payment_entity.get('notes') or {}).get('qr_code_id')
    if not qr_id and payment_entity.get('notes', {}).get('order_number'):
        qr_obj = RazorpayQRCode.objects.filter(
            order__order_number=payment_entity['notes']['order_number']
        ).order_by('-created_at').first()
        qr_id = qr_obj.qr_id if qr_obj else None

    if not qr_id:
        return {'duplicate': False, 'processed': False, 'reason': 'No matching QR code in payload'}

    try:
        qr_record = RazorpayQRCode.objects.select_related('order', 'payment').get(qr_id=qr_id)
    except RazorpayQRCode.DoesNotExist:
        return {'duplicate': False, 'processed': False, 'reason': 'QR record not found'}

    if event == 'qr_code.credited' or (event == 'payment.captured' and payment_entity):
        if payment_entity.get('status') in ('captured', 'authorized', None) and payment_entity.get('id'):
            _mark_qr_and_order_paid(qr_id, payment_entity)
            return {'duplicate': False, 'processed': True, 'event': event, 'qr_id': qr_id}

    if event == 'qr_code.closed':
        close_reason = (qr_entity.get('close_reason') or '').lower()
        if close_reason == 'paid' and payment_entity.get('id'):
            _mark_qr_and_order_paid(qr_id, payment_entity)
        elif qr_record.status != 'paid':
            qr_record.status = 'expired' if close_reason == 'expired' else 'cancelled'
            qr_record.closed_at = timezone.now()
            qr_record.raw_response = {**qr_record.raw_response, 'webhook_closed': qr_entity}
            qr_record.save(update_fields=['status', 'closed_at', 'raw_response', 'updated_at'])
            if qr_record.payment and qr_record.payment.status == 'pending':
                qr_record.payment.status = 'failed'
                qr_record.payment.save(update_fields=['status', 'updated_at'])
        return {'duplicate': False, 'processed': True, 'event': event, 'qr_id': qr_id}

    if event == 'payment.failed' and qr_record.status != 'paid':
        qr_record.failure_reason = (
            payment_entity.get('error_description')
            or payment_entity.get('error_reason')
            or 'Payment failed.'
        )
        qr_record.razorpay_payment_id = payment_entity.get('id') or qr_record.razorpay_payment_id
        qr_record.raw_response = {**qr_record.raw_response, 'webhook_failed': payment_entity}
        qr_record.save(update_fields=['failure_reason', 'razorpay_payment_id', 'raw_response', 'updated_at'])
        return {'duplicate': False, 'processed': True, 'event': event, 'qr_id': qr_id}

    return {'duplicate': False, 'processed': False, 'event': event}
