from django.urls import path
from .views import CreateRazorpayOrderView, VerifyPaymentView, PaymentHistoryView

urlpatterns = [
    path('payments/create-order', CreateRazorpayOrderView.as_view(), name='payment-create'),
    path('payments/verify', VerifyPaymentView.as_view(), name='payment-verify'),
    path('payments/history', PaymentHistoryView.as_view(), name='payment-history'),
]
