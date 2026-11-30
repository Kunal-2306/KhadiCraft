from django.utils import timezone
from django.core.cache import cache
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken

from apps.utils import (
    generate_otp, hash_otp, verify_otp_hash,
    otp_expires_at, send_otp_email,
    success_response, error_response,
)
from .serializers import (
    RegisterSerializer, LoginSerializer, OtpRequestSerializer,
    OtpVerifySerializer, ForgotPasswordSerializer, ResetPasswordSerializer,
    UserSerializer,
)
from django.contrib.auth import get_user_model
import requests as _requests

User = get_user_model()

# ── Rate-limit / cooldown constants ───────────────────────────────────────────
OTP_RESEND_COOLDOWN_SECONDS = 60     # min gap between sends
OTP_MAX_ATTEMPTS = 5                 # wrong guesses before lockout
OTP_LOCKOUT_SECONDS = 300            # 5-minute lockout after max attempts
OTP_RATE_LIMIT_WINDOW = 3600         # 1-hour window
OTP_RATE_LIMIT_MAX = 5               # max sends per hour per email


def _user_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {'access': str(refresh.access_token), 'refresh': str(refresh)}


# ── Cache key helpers ──────────────────────────────────────────────────────────

def _resend_key(email):   return f"otp_resend:{email}"
def _attempts_key(email): return f"otp_attempts:{email}"
def _rate_key(email):     return f"otp_rate:{email}"
def _resend_ts_key(email): return f"otp_resend_ts:{email}"


def _check_resend_cooldown(email):
    """Returns seconds remaining, or 0 if cooldown has passed."""
    sent_at = cache.get(_resend_ts_key(email))
    if sent_at is None:
        return 0
    elapsed = timezone.now().timestamp() - sent_at
    remaining = int(OTP_RESEND_COOLDOWN_SECONDS - elapsed)
    return max(0, remaining)


def _check_rate_limit(email):
    """Returns True if the user has exceeded max sends per hour."""
    count = cache.get(_rate_key(email), 0)
    return count >= OTP_RATE_LIMIT_MAX


def _record_otp_sent(email):
    """Record a send in both cooldown and rate-limit caches."""
    cache.set(_resend_ts_key(email), timezone.now().timestamp(), timeout=OTP_RESEND_COOLDOWN_SECONDS + 5)
    count = cache.get(_rate_key(email), 0)
    cache.set(_rate_key(email), count + 1, timeout=OTP_RATE_LIMIT_WINDOW)


def _record_failed_attempt(email):
    """Increment failed attempt counter; return current count."""
    key = _attempts_key(email)
    count = cache.get(key, 0) + 1
    cache.set(key, count, timeout=OTP_LOCKOUT_SECONDS)
    return count


def _clear_attempts(email):
    cache.delete(_attempts_key(email))


def _is_locked_out(email):
    return cache.get(_attempts_key(email), 0) >= OTP_MAX_ATTEMPTS


# ── Auth views ────────────────────────────────────────────────────────────────

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        d = ser.validated_data
        user = User.objects.create_user(
            email=d['email'], password=d['password'],
            name=d['name'], phone=d['phone'], role='customer',
        )
        otp = generate_otp()
        user.otp = hash_otp(otp)          # store hash, never plain
        user.otp_expires_at = otp_expires_at()
        user.save()

        delivered = send_otp_email(user, otp, 'verify')
        _record_otp_sent(user.email)

        tokens = _user_tokens(user)
        msg = (
            'Registration successful. OTP sent to your email.'
            if delivered
            else 'Registration successful. Email delivery failed — contact support.'
        )
        return success_response(
            {'tokens': tokens, 'user': UserSerializer(user, context={'request': request}).data},
            msg, 201,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        d = ser.validated_data
        try:
            user = User.objects.get(email=d['email'])
        except User.DoesNotExist:
            return error_response('Invalid email or password.', status=401)

        if not user.check_password(d['password']):
            return error_response('Invalid email or password.', status=401)

        if not user.is_active_account:
            return error_response('Your account has been suspended. Contact support.', status=403)

        tokens = _user_tokens(user)
        return success_response(
            {'tokens': tokens, 'user': UserSerializer(user, context={'request': request}).data},
            'Login successful.',
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            token = RefreshToken(request.data.get('refresh'))
            token.blacklist()
        except Exception:
            pass
        return success_response(message='Logged out successfully.')


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success_response(
            {'user': UserSerializer(request.user, context={'request': request}).data}
        )


class SendOtpView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = OtpRequestSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        email = ser.validated_data['email']

        # Rate limit: max 5 sends per hour
        if _check_rate_limit(email):
            return error_response(
                'Too many OTP requests. Please try again in an hour.', status=429
            )

        # Resend cooldown: 60 seconds between sends
        cooldown = _check_resend_cooldown(email)
        if cooldown > 0:
            return error_response(
                f'Please wait {cooldown} seconds before requesting a new OTP.', status=429
            )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            # Return generic message — don't reveal whether email is registered
            return success_response(message='If that email is registered, an OTP has been sent.')

        otp = generate_otp()
        user.otp = hash_otp(otp)
        user.otp_expires_at = otp_expires_at()
        user.save()
        _clear_attempts(email)           # reset attempt counter on new OTP
        _record_otp_sent(email)

        delivered = send_otp_email(user, otp, 'verify')
        if not delivered:
            return error_response(
                'Failed to send OTP email. Please check your email address or try again.', status=502
            )

        return success_response(message='OTP sent to your email address. Valid for 5 minutes.')


class VerifyOtpView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = OtpVerifySerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        d = ser.validated_data
        email = d['email']

        # Lockout check
        if _is_locked_out(email):
            return error_response(
                'Too many incorrect attempts. Please request a new OTP.', status=429
            )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return error_response('User not found.', status=404)

        if not user.otp:
            return error_response('No OTP requested. Please request a new one.', status=400)

        if timezone.now() > user.otp_expires_at:
            user.otp = None
            user.otp_expires_at = None
            user.save()
            return error_response('OTP has expired. Please request a new one.', status=400)

        # Verify against stored hash (constant-time)
        if not verify_otp_hash(d['otp'], user.otp):
            attempts = _record_failed_attempt(email)
            remaining = max(0, OTP_MAX_ATTEMPTS - attempts)
            if remaining == 0:
                return error_response(
                    'Too many incorrect attempts. Please request a new OTP.', status=429
                )
            return error_response(
                f'Incorrect OTP. {remaining} attempt{"s" if remaining != 1 else ""} remaining.',
                status=400
            )

        # Success — clear OTP and mark verified
        user.email_verified = True
        user.otp = None
        user.otp_expires_at = None
        user.save()
        _clear_attempts(email)

        return success_response(message='Email verified successfully.')


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = ForgotPasswordSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        email = ser.validated_data['email']

        if _check_rate_limit(email):
            return error_response(
                'Too many requests. Please try again in an hour.', status=429
            )

        cooldown = _check_resend_cooldown(email)
        if cooldown > 0:
            return error_response(
                f'Please wait {cooldown} seconds before requesting another OTP.', status=429
            )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return success_response(message='If that email is registered, a reset OTP has been sent.')

        otp = generate_otp()
        user.otp = hash_otp(otp)
        user.otp_expires_at = otp_expires_at()
        user.save()
        _clear_attempts(email)
        _record_otp_sent(email)

        delivered = send_otp_email(user, otp, 'reset')
        if not delivered:
            return error_response('Failed to send OTP email. Please try again.', status=502)

        return success_response(message='Password reset OTP sent to your email. Valid for 5 minutes.')


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = ResetPasswordSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        d = ser.validated_data
        email = d['email']

        if _is_locked_out(email):
            return error_response(
                'Too many incorrect attempts. Please request a new OTP.', status=429
            )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return error_response('User not found.', status=404)

        if not user.otp:
            return error_response('No OTP requested. Please request a new one.', status=400)

        if timezone.now() > user.otp_expires_at:
            user.otp = None
            user.otp_expires_at = None
            user.save()
            return error_response('OTP has expired. Please request a new one.', status=400)

        if not verify_otp_hash(d['otp'], user.otp):
            attempts = _record_failed_attempt(email)
            remaining = max(0, OTP_MAX_ATTEMPTS - attempts)
            if remaining == 0:
                return error_response(
                    'Too many incorrect attempts. Please request a new OTP.', status=429
                )
            return error_response(
                f'Incorrect OTP. {remaining} attempt{"s" if remaining != 1 else ""} remaining.',
                status=400
            )

        user.set_password(d['password'])
        user.otp = None
        user.otp_expires_at = None
        user.save()
        _clear_attempts(email)

        return success_response(message='Password reset successfully. You can now log in.')


class GoogleLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        id_token     = request.data.get('credential')
        access_token = request.data.get('access_token') or request.data.get('token')
        g = None

        if id_token:
            try:
                resp = _requests.get(
                    f'https://oauth2.googleapis.com/tokeninfo?id_token={id_token}',
                    timeout=10,
                )
                resp.raise_for_status()
                g = resp.json()
                if 'error' in g:
                    return error_response('Invalid Google ID token.', status=401)
            except Exception:
                return error_response('Failed to verify Google ID token.', status=401)

        elif access_token:
            try:
                resp = _requests.get(
                    'https://www.googleapis.com/oauth2/v3/userinfo',
                    headers={'Authorization': f'Bearer {access_token}'},
                    timeout=10,
                )
                resp.raise_for_status()
                g = resp.json()
            except Exception:
                return error_response('Failed to verify Google access token.', status=401)

        else:
            return error_response('Google credential or access token is required.', status=422)

        email = g.get('email')
        if not email:
            return error_response('Could not retrieve email from Google.', status=401)

        name   = g.get('name') or email.split('@')[0]
        avatar = g.get('picture', '')

        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                'name': name, 'role': 'customer',
                'email_verified': True, 'is_active_account': True, 'avatar': avatar,
            },
        )
        if not created and avatar and not user.avatar:
            user.avatar = avatar
            user.save(update_fields=['avatar'])

        if not user.is_active_account:
            return error_response('Your account has been suspended.', status=403)

        tokens = _user_tokens(user)
        return success_response(
            {'tokens': tokens, 'user': UserSerializer(user, context={'request': request}).data},
            'Login successful.' if not created else 'Account created via Google.',
        )
