from django.urls import path
from .views import (
    WholesaleApplyView, WholesaleStatusView,
    WholesaleRegisterView, QuoteRequestView, MyQuotesView,
)

urlpatterns = [
    path('wholesale/apply', WholesaleApplyView.as_view(), name='wholesale-apply'),
    path('wholesale/register', WholesaleRegisterView.as_view(), name='wholesale-register'),
    path('wholesale/status', WholesaleStatusView.as_view(), name='wholesale-status'),
    path('wholesale/quote-request', QuoteRequestView.as_view(), name='wholesale-quote-request'),
    path('wholesale/quotes', MyQuotesView.as_view(), name='wholesale-my-quotes'),
]
