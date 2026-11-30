from django.urls import path
from .views import (
    CreateRazorpayOrderView,
    VerifyPaymentView,
    PaymentHistoryView,
    YoupiConfigView,
    CreateYoupiSessionView,
    YoupiPaymentStatusView,
    YoupiWebhookView,
    AdminVerifyYoupiPaymentView,
    CheckoutOtpSendView,
    CheckoutOtpVerifyView,
    YoupiQrView,
    YoupiSubmitUtrView,
)

urlpatterns = [
    # Razorpay
    path('payments/create-order',      CreateRazorpayOrderView.as_view(), name='payment-create'),
    path('payments/verify',            VerifyPaymentView.as_view(),       name='payment-verify'),
    path('payments/history',           PaymentHistoryView.as_view(),      name='payment-history'),

    # YouPI-PG — merchant config (admin only)
    path('payments/youpi/config',      YoupiConfigView.as_view(),         name='youpi-config'),

    # YouPI-PG — customer flow
    path('payments/youpi/create-session', CreateYoupiSessionView.as_view(),   name='youpi-create-session'),
    path('payments/youpi/status/<str:session_id>', YoupiPaymentStatusView.as_view(), name='youpi-status'),
    path('payments/youpi/webhook',     YoupiWebhookView.as_view(),        name='youpi-webhook'),
    path('payments/youpi/qr/<str:session_id>', YoupiQrView.as_view(),     name='youpi-qr'),
    path('payments/youpi/submit-utr',  YoupiSubmitUtrView.as_view(),      name='youpi-submit-utr'),

    # Checkout email OTP
    path('payments/checkout-otp/send',   CheckoutOtpSendView.as_view(),   name='checkout-otp-send'),
    path('payments/checkout-otp/verify', CheckoutOtpVerifyView.as_view(), name='checkout-otp-verify'),

    # YouPI-PG — admin manual verification
    path('payments/youpi/admin-verify', AdminVerifyYoupiPaymentView.as_view(), name='youpi-admin-verify'),
]
