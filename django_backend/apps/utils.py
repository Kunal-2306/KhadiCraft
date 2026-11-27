import os
import uuid
import random
import string
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings


def generate_otp() -> str:
    """Generate a 6-digit zero-padded OTP."""
    return str(random.randint(0, 999999)).zfill(6)


def otp_expires_at():
    return timezone.now() + timezone.timedelta(minutes=10)


def generate_order_number() -> str:
    return f"ORD-{uuid.uuid4().hex[:12].upper()}"


def generate_custom_order_number() -> str:
    return f"CUST-{uuid.uuid4().hex[:12].upper()}"


def generate_quote_number() -> str:
    return f"QT-{uuid.uuid4().hex[:10].upper()}"


def send_otp_email(user, otp: str, email_type: str = 'verify') -> None:
    """Send OTP email to the user. Silently ignores failures."""
    subject = (
        'Password Reset OTP - KhadiCraft'
        if email_type == 'reset'
        else 'Email Verification OTP - KhadiCraft'
    )
    html_body = _build_otp_html(user.name, otp, subject)
    try:
        send_mail(
            subject=subject,
            message=f'Your OTP is: {otp}. Valid for 10 minutes.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_body,
            fail_silently=True,
        )
    except Exception:
        pass


def _build_otp_html(name: str, otp: str, title: str) -> str:
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8"></head>
<body style="font-family:Arial,sans-serif;background:#f4f4f4;margin:0;padding:20px">
<div style="max-width:500px;margin:0 auto;background:#fff;border-radius:8px;overflow:hidden">
  <div style="background:#1B4332;padding:28px 32px;text-align:center">
    <h2 style="color:#fff;margin:0;font-size:1.4rem">KhadiCraft by Goldy</h2>
    <p style="color:rgba(255,255,255,0.7);margin:6px 0 0;font-size:0.85rem">Pure. Handwoven. Timeless.</p>
  </div>
  <div style="padding:32px">
    <p style="color:#333;font-size:1rem">Hi {name},</p>
    <p style="color:#555;font-size:0.9rem;line-height:1.7">{title}</p>
    <div style="background:#f8f5f0;border:2px dashed #C5933A;border-radius:8px;padding:24px;text-align:center;margin:24px 0">
      <p style="color:#888;font-size:0.75rem;margin:0 0 8px;letter-spacing:2px;text-transform:uppercase">Your OTP</p>
      <div style="font-size:2.5rem;font-weight:bold;color:#1B4332;letter-spacing:12px">{otp}</div>
      <p style="color:#888;font-size:0.75rem;margin:10px 0 0">Valid for 10 minutes only</p>
    </div>
    <p style="color:#999;font-size:0.8rem">If you didn't request this, please ignore this email.</p>
  </div>
  <div style="background:#f8f5f0;padding:16px;text-align:center">
    <p style="color:#aaa;font-size:0.75rem;margin:0">© 2025 KhadiCraft by Goldy · Rampur Maniharan, Saharanpur, India</p>
  </div>
</div>
</body></html>"""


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
    """Save an uploaded file and return its relative path."""
    ext = os.path.splitext(file_obj.name)[1].lower()
    filename = f"{uuid.uuid4().hex}{ext}"
    rel_path = os.path.join(folder, filename)
    full_path = os.path.join(settings.MEDIA_ROOT, rel_path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'wb+') as dest:
        for chunk in file_obj.chunks():
            dest.write(chunk)
    return rel_path
