from django.urls import path
from .views import (
    RegisterView, LoginView, LogoutView, MeView,
    SendOtpView, VerifyOtpView, ForgotPasswordView, ResetPasswordView,
    GoogleLoginView,
)

urlpatterns = [
    path('register', RegisterView.as_view(), name='auth-register'),
    path('login', LoginView.as_view(), name='auth-login'),
    path('google', GoogleLoginView.as_view(), name='auth-google'),
    path('logout', LogoutView.as_view(), name='auth-logout'),
    path('me', MeView.as_view(), name='auth-me'),
    path('send-otp', SendOtpView.as_view(), name='auth-send-otp'),
    path('verify-otp', VerifyOtpView.as_view(), name='auth-verify-otp'),
    path('forgot-password', ForgotPasswordView.as_view(), name='auth-forgot-password'),
    path('reset-password', ResetPasswordView.as_view(), name='auth-reset-password'),
]
