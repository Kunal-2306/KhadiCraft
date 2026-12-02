from django.urls import path
from .views import (
    # Razorpay
    CreateRazorpayOrderView,
    VerifyPaymentView,
    PaymentStatusView,
    MarkPaymentFailedView,
    PaymentHistoryView,
    # Razorpay Dynamic QR
    CreateRazorpayQRView,
    RazorpayQRStatusView,
    CancelRazorpayQRView,
    RazorpayQRWebhookView,
    # Checkout email OTP
    CheckoutOtpSendView,
    CheckoutOtpVerifyView,
    # Direct UPI (no YOUPI server required)
    UpiDirectSessionView,
    UpiSubmitUtrView,
    UpiConfigView,
    UpiPendingPaymentsView,
    AdminVerifyUpiPaymentView,
)

urlpatterns = [
    # Razorpay
    path('payments/create-order',             CreateRazorpayOrderView.as_view(), name='payment-create'),
    path('payments/verify',                   VerifyPaymentView.as_view(),       name='payment-verify'),
    path('payments/failed',                   MarkPaymentFailedView.as_view(),   name='payment-failed'),
    path('payments/status/<str:order_ref>',   PaymentStatusView.as_view(),       name='payment-status'),
    path('payments/history',                  PaymentHistoryView.as_view(),      name='payment-history'),

    # Razorpay Dynamic QR Code
    path('payments/razorpay-qr/create',          CreateRazorpayQRView.as_view(),  name='razorpay-qr-create'),
    path('payments/razorpay-qr/status/<str:qr_id>', RazorpayQRStatusView.as_view(), name='razorpay-qr-status'),
    path('payments/razorpay-qr/cancel',          CancelRazorpayQRView.as_view(),  name='razorpay-qr-cancel'),
    path('payments/razorpay-qr/webhook',         RazorpayQRWebhookView.as_view(), name='razorpay-qr-webhook'),

    # Checkout email OTP (Brevo)
    path('payments/checkout-otp/send',   CheckoutOtpSendView.as_view(),   name='checkout-otp-send'),
    path('payments/checkout-otp/verify', CheckoutOtpVerifyView.as_view(), name='checkout-otp-verify'),

    # Direct UPI
    path('payments/upi/create-session', UpiDirectSessionView.as_view(),   name='upi-create-session'),
    path('payments/upi/submit-utr',     UpiSubmitUtrView.as_view(),       name='upi-submit-utr'),
    path('payments/upi/config',         UpiConfigView.as_view(),          name='upi-config'),
    path('payments/upi/pending',        UpiPendingPaymentsView.as_view(), name='upi-pending'),
    path('payments/upi/verify',         AdminVerifyUpiPaymentView.as_view(), name='upi-verify'),
]
