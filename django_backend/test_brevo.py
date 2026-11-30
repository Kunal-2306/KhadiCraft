"""
Brevo delivery test — sends a real email to kc709079@gmail.com.
Run:  python test_brevo.py

Reads BREVO_API_KEY, BREVO_SENDER_EMAIL, BREVO_SENDER_NAME from .env via Django settings.
Never prints the API key.
"""
import django, os
os.environ['DJANGO_SETTINGS_MODULE'] = 'khadicraft.settings'
django.setup()

from django.conf import settings

print("=" * 55)
print("Brevo Transactional Email — Delivery Test")
print("=" * 55)

# Confirm env vars loaded (show only partial key for safety)
api_key      = getattr(settings, 'BREVO_API_KEY', '')
sender_email = getattr(settings, 'BREVO_SENDER_EMAIL', '')
sender_name  = getattr(settings, 'BREVO_SENDER_NAME', '')

if not api_key:
    print("✗ BREVO_API_KEY not set in .env — aborting.")
    exit(1)

print(f"  API key    : {api_key[:12]}...{api_key[-6:]} ({len(api_key)} chars)")
print(f"  Sender     : {sender_name} <{sender_email}>")

TO_EMAIL = "kc709079@gmail.com"
TO_NAME  = "Kunal — KhadiCraft Test"

# Build test email content
HTML = f"""<!DOCTYPE html>
<html>
<body style="font-family:Arial,sans-serif;background:#f4f1eb;padding:30px">
<div style="max-width:520px;margin:0 auto;background:#fff;border-radius:12px;overflow:hidden">
  <div style="background:#1B4332;padding:28px;text-align:center">
    <h2 style="color:#fff;margin:0">KhadiCraft by Goldy</h2>
    <p style="color:rgba(255,255,255,0.7);margin:4px 0 0;font-size:0.8rem">Brevo Integration Test</p>
  </div>
  <div style="padding:32px">
    <p style="color:#1B4332;font-weight:bold;font-size:1.1rem">✅ Brevo is working!</p>
    <p style="color:#555">This is a real transactional email sent from the KhadiCraft backend
    via the Brevo API (sib-api-v3-sdk).</p>
    <div style="background:#f0fdf4;border:2px dashed #1B4332;border-radius:8px;padding:20px;margin:20px 0;text-align:center">
      <p style="margin:0;color:#666;font-size:0.8rem">Test OTP (not real)</p>
      <div style="font-size:2.2rem;font-weight:bold;color:#1B4332;letter-spacing:12px;font-family:monospace">847291</div>
      <p style="margin:8px 0 0;color:#C5933A;font-size:0.75rem">⏱ Would expire in 5 minutes</p>
    </div>
    <p style="color:#999;font-size:0.78rem">
      Sender  : {sender_email}<br>
      To      : {TO_EMAIL}<br>
      SDK     : sib-api-v3-sdk (Brevo Python SDK)
    </p>
  </div>
  <div style="background:#f8f4ee;padding:14px;text-align:center">
    <p style="color:#aaa;font-size:0.72rem;margin:0">KhadiCraft by Goldy · Rampur Maniharan, Saharanpur</p>
  </div>
</div>
</body></html>"""

TEXT = "Brevo test: KhadiCraft backend email integration is working. Test OTP: 847291 (not real)"

print(f"\n  Sending to : {TO_EMAIL}")
print("  Calling    : Brevo TransactionalEmailsApi.send_transac_email() ...")

try:
    import sib_api_v3_sdk

    config = sib_api_v3_sdk.Configuration()
    config.api_key['api-key'] = api_key

    api_instance = sib_api_v3_sdk.TransactionalEmailsApi(
        sib_api_v3_sdk.ApiClient(config)
    )

    email = sib_api_v3_sdk.SendSmtpEmail(
        sender={'name': sender_name, 'email': sender_email},
        to=[{'email': TO_EMAIL, 'name': TO_NAME}],
        subject='✅ KhadiCraft Brevo Test — Email Delivery Confirmed',
        html_content=HTML,
        text_content=TEXT,
    )

    response = api_instance.send_transac_email(email)
    msg_id = getattr(response, 'message_id', str(response))

    print(f"\n  ✅ SUCCESS — Email delivered!")
    print(f"  Message ID : {msg_id}")
    print(f"\n  → Check inbox / spam at {TO_EMAIL}")

except Exception as exc:
    print(f"\n  ✗ FAILED: {type(exc).__name__}: {exc}")
    print("\n  Possible causes:")
    print("    • API key revoked or incorrect")
    print("    • Sender email not verified in Brevo")
    print("    • Network / firewall issue")
    exit(1)

print("\n" + "=" * 55)
print("Test complete — Brevo integration confirmed working.")
print("=" * 55)
