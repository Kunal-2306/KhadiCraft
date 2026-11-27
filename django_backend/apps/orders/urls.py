from django.urls import path
from .views import (
    OrderListCreateView, OrderDetailView,
    OrderCancelView, OrderTrackView, OrderInvoiceView,
)

urlpatterns = [
    path('orders', OrderListCreateView.as_view(), name='order-list-create'),
    path('orders/<str:order_number>', OrderDetailView.as_view(), name='order-detail'),
    path('orders/<int:pk>/cancel', OrderCancelView.as_view(), name='order-cancel'),
    path('orders/<int:pk>/invoice', OrderInvoiceView.as_view(), name='order-invoice'),
    path('orders/<str:order_number>/track', OrderTrackView.as_view(), name='order-track'),
]
