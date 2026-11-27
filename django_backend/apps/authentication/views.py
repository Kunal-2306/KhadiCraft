from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken

from apps.utils import (
    generate_otp, otp_expires_at, send_otp_email,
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


def _user_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    }


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        d = ser.validated_data
        user = User.objects.create_user(
            email=d['email'],
            password=d['password'],
            name=d['name'],
            phone=d['phone'],
            role='customer',
        )
        otp = generate_otp()
        user.otp = otp
        user.otp_expires_at = otp_expires_at()
        user.save()
        send_otp_email(user, otp, 'verify')

        tokens = _user_tokens(user)
        return success_response(
            {'tokens': tokens, 'user': UserSerializer(user, context={'request': request}).data},
            'Registration successful. Please verify your email with the OTP sent.',
            201,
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
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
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

        user = User.objects.get(email=ser.validated_data['email'])
        otp = generate_otp()
        user.otp = otp
        user.otp_expires_at = otp_expires_at()
        user.save()
        send_otp_email(user, otp, 'verify')
        return success_response(message='OTP sent to your email address.')


class VerifyOtpView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = OtpVerifySerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        d = ser.validated_data
        try:
            user = User.objects.get(email=d['email'])
        except User.DoesNotExist:
            return error_response('User not found.', status=404)

        if not user.otp or user.otp != d['otp']:
            return error_response('Invalid OTP.', status=400)

        if timezone.now() > user.otp_expires_at:
            return error_response('OTP has expired. Please request a new one.', status=400)

        user.email_verified = True
        user.otp = None
        user.otp_expires_at = None
        user.save()
        return success_response(message='Email verified successfully.')


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = ForgotPasswordSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        user = User.objects.get(email=ser.validated_data['email'])
        otp = generate_otp()
        user.otp = otp
        user.otp_expires_at = otp_expires_at()
        user.save()
        send_otp_email(user, otp, 'reset')
        return success_response(message='Password reset OTP sent to your email.')


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = ResetPasswordSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        d = ser.validated_data
        try:
            user = User.objects.get(email=d['email'])
        except User.DoesNotExist:
            return error_response('User not found.', status=404)

        if not user.otp or user.otp != d['otp']:
            return error_response('Invalid OTP.', status=400)

        if timezone.now() > user.otp_expires_at:
            return error_response('OTP has expired.', status=400)

        user.set_password(d['password'])
        user.otp = None
        user.otp_expires_at = None
        user.save()
        return success_response(message='Password reset successfully. You can now login.')


class GoogleLoginView(APIView):
    """
    Accept a Google OAuth access token from the frontend, verify it against
    Google's tokeninfo endpoint, then sign-in or auto-register the user.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        # Frontend (Google Identity Services) sends an ID token as 'credential'
        # Older OAuth2 flows may send an access_token instead
        id_token = request.data.get('credential')
        access_token = request.data.get('access_token') or request.data.get('token')

        g = None

        # Path 1: verify GSI ID token via Google tokeninfo endpoint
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

        # Path 2: verify OAuth2 access token via userinfo endpoint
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

        if not g:
            return error_response('Failed to verify Google token.', status=401)

        email = g.get('email')
        if not email:
            return error_response('Could not retrieve email from Google.', status=401)

        name = g.get('name') or email.split('@')[0]
        avatar = g.get('picture', '')

        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                'name': name,
                'role': 'customer',
                'email_verified': True,
                'is_active_account': True,
                'avatar': avatar,
            },
        )

        if not created:
            # Keep avatar fresh
            if avatar and not user.avatar:
                user.avatar = avatar
                user.save(update_fields=['avatar'])

        if not user.is_active_account:
            return error_response('Your account has been suspended. Contact support.', status=403)

        tokens = _user_tokens(user)
        return success_response(
            {'tokens': tokens, 'user': UserSerializer(user, context={'request': request}).data},
            'Login successful.' if not created else 'Account created via Google.',
        )
