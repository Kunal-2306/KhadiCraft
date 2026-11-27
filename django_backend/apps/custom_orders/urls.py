from django.urls import path
from .views import (
    CustomOrderListCreateView, CustomOrderDetailView,
    CustomOrderCancelView, UploadReferenceView,
)

urlpatterns = [
    path('custom-orders', CustomOrderListCreateView.as_view(), name='custom-order-list-create'),
    path('custom-orders/<str:number>', CustomOrderDetailView.as_view(), name='custom-order-detail'),
    path('custom-orders/<int:pk>/cancel', CustomOrderCancelView.as_view(), name='custom-order-cancel'),
    path('custom-orders/<int:pk>/upload-reference', UploadReferenceView.as_view(), name='custom-order-upload'),
]
