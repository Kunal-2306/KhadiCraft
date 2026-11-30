import os
import uuid
import secrets
import hashlib
from datetime import timedelta

from django.utils import timezone
from django.conf import settings


# ── OTP helpers ───────────────────────────────────────────────────────────────

def generate_otp() -> str:
    """Cryptographically secure 6-digit OTP (secrets module, not random)."""
    return str(secrets.randbelow(1_000_000)).zfill(6)


def hash_otp(otp: str) -> str:
    """SHA-256 hash the OTP before storing. Never store plain OTPs."""
    return hashlib.sha256(otp.encode()).hexdigest()


def otp_expires_at():
    """OTP expires in 5 minutes."""
    return timezone.now() + timedelta(minutes=5)


def verify_otp_hash(plain_otp: str, stored_hash: str) -> bool:
    """Constant-time comparison against stored hash."""
    return secrets.compare_digest(hash_otp(plain_otp), stored_hash)


# ── Email delivery via Brevo ──────────────────────────────────────────────────

def send_otp_email(user, otp: str, email_type: str = 'verify') -> bool:
    """
    Send OTP email via Brevo transactional API.
    Falls back to Django's email backend if BREVO_API_KEY is not set.
    Returns True on success, False on failure.
    Never logs the OTP value.
    """
    if email_type == 'reset':
        subject = 'Password Reset OTP — KhadiCraft'
    elif email_type == 'checkout':
        subject = 'Payment Verification OTP — KhadiCraft'
    else:
        subject = 'Email Verification OTP — KhadiCraft'
    html_body = _build_otp_html(user.name, otp, email_type)
    text_body = f'Your KhadiCraft OTP is: {otp}. Valid for 5 minutes. Do not share it.'

    brevo_key = getattr(settings, 'BREVO_API_KEY', '')
    if brevo_key:
        return _send_via_brevo(
            api_key=brevo_key,
            to_email=user.email,
            to_name=user.name,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )
    else:
        # Fallback: Django email backend (console in dev, SMTP in production)
        return _send_via_django(user.email, subject, text_body, html_body)


def _send_via_brevo(api_key, to_email, to_name, subject, html_body, text_body) -> bool:
    """Send via Brevo REST API (sib-api-v3-sdk)."""
    try:
        import sib_api_v3_sdk
        from sib_api_v3_sdk.rest import ApiException

        config = sib_api_v3_sdk.Configuration()
        config.api_key['api-key'] = api_key

        api = sib_api_v3_sdk.TransactionalEmailsApi(
            sib_api_v3_sdk.ApiClient(config)
        )

        sender_email = getattr(settings, 'BREVO_SENDER_EMAIL', settings.DEFAULT_FROM_EMAIL)
        sender_name  = getattr(settings, 'BREVO_SENDER_NAME', 'KhadiCraft by Goldy')
        # Strip angle-bracket format if present  e.g. "Name <email>"
        if '<' in sender_email:
            sender_name  = sender_email.split('<')[0].strip()
            sender_email = sender_email.split('<')[1].rstrip('>')

        email = sib_api_v3_sdk.SendSmtpEmail(
            sender={'name': sender_name, 'email': sender_email},
            to=[{'email': to_email, 'name': to_name}],
            subject=subject,
            html_content=html_body,
            text_content=text_body,
        )
        api.send_transac_email(email)
        return True

    except Exception as exc:
        # Log error type but NOT the OTP or the full traceback (may contain OTP in locals)
        import logging
        logging.getLogger('khadicraft').error(
            'Brevo email send failed: %s', type(exc).__name__
        )
        return False


def _send_via_django(to_email, subject, text_body, html_body) -> bool:
    """Fallback: Django email backend."""
    try:
        from django.core.mail import send_mail
        send_mail(
            subject=subject,
            message=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[to_email],
            html_message=html_body,
            fail_silently=False,
        )
        return True
    except Exception:
        return False


def _build_otp_html(name: str, otp: str, email_type: str) -> str:
    if email_type == 'reset':
        purpose = 'You requested a password reset for your KhadiCraft account.'
    elif email_type == 'checkout':
        purpose = 'Use this OTP to verify your identity before completing your payment.'
    else:
        purpose = 'Please use the OTP below to verify your email address.'
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f4f1eb;font-family:Georgia,serif">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f1eb;padding:40px 20px">
  <tr><td align="center">
    <table width="560" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 4px 24px rgba(27,67,50,0.10)">
      <!-- Header -->
      <tr>
        <td style="background:#1B4332;padding:32px 40px;text-align:center">
          <p style="margin:0;font-size:1.5rem;color:#ffffff;letter-spacing:2px">KhadiCraft</p>
          <p style="margin:6px 0 0;font-size:0.78rem;color:rgba(255,255,255,0.65);letter-spacing:3px;text-transform:uppercase">by Goldy</p>
        </td>
      </tr>
      <!-- Body -->
      <tr>
        <td style="padding:40px 40px 32px">
          <p style="margin:0 0 8px;font-size:1rem;color:#1B4332;font-weight:bold">Hi {name},</p>
          <p style="margin:0 0 28px;font-size:0.88rem;color:#555;line-height:1.7">{purpose}</p>
          <!-- OTP box -->
          <table width="100%" cellpadding="0" cellspacing="0">
            <tr>
              <td align="center" style="background:#f8f4ee;border:2px dashed #C5933A;border-radius:10px;padding:28px">
                <p style="margin:0 0 10px;font-size:0.7rem;color:#999;letter-spacing:3px;text-transform:uppercase">One-Time Password</p>
                <p style="margin:0;font-size:2.6rem;font-weight:bold;color:#1B4332;letter-spacing:14px;font-family:monospace">{otp}</p>
                <p style="margin:12px 0 0;font-size:0.72rem;color:#C5933A;font-weight:600">⏱ Valid for 5 minutes only</p>
              </td>
            </tr>
          </table>
          <p style="margin:28px 0 0;font-size:0.78rem;color:#aaa;line-height:1.7">
            If you did not request this OTP, please ignore this email.<br>
            Never share this OTP with anyone — KhadiCraft will never ask for it.
          </p>
        </td>
      </tr>
      <!-- Footer -->
      <tr>
        <td style="background:#f8f4ee;padding:18px 40px;text-align:center">
          <p style="margin:0;font-size:0.72rem;color:#bbb">© 2025 KhadiCraft by Goldy · Rampur Maniharan, Saharanpur, India</p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>"""


# ── Other utilities ───────────────────────────────────────────────────────────

def generate_order_number() -> str:
    return f"ORD-{uuid.uuid4().hex[:12].upper()}"


def generate_custom_order_number() -> str:
    return f"CUST-{uuid.uuid4().hex[:12].upper()}"


def generate_quote_number() -> str:
    return f"QT-{uuid.uuid4().hex[:10].upper()}"


def success_response(data=None, message='', status=200):
    from rest_framework.response import Response
    payload = {'success': True}
    if message:
        payload['message'] = message
    if data is not None:
        if isinstance(data, dict):
            payload.update(data)
        else:
            payload['data'] = data
    return Response(payload, status=status)


def error_response(message='An error occurred.', errors=None, status=400):
    from rest_framework.response import Response
    payload = {'success': False, 'message': message}
    if errors:
        payload['errors'] = errors
    return Response(payload, status=status)


def upload_file(file_obj, folder: str) -> str:
    """
    Save an uploaded file using Django's storage backend and return its relative path.
    Works with both local filesystem (dev) and S3 (production).
    """
    from django.core.files.storage import default_storage
    from django.core.files.base import ContentFile

    ext = os.path.splitext(file_obj.name)[1].lower()
    filename = f"{uuid.uuid4().hex}{ext}"
    rel_path = f"{folder}/{filename}"

    # Read all content into memory (InMemoryUploadedFile already supports this)
    content = b''.join(file_obj.chunks())
    saved_path = default_storage.save(rel_path, ContentFile(content))
    return saved_path
