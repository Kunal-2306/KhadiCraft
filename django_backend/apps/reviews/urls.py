from django.urls import path
from .views import ProductReviewsView, ReviewCreateView, ReviewDetailView

urlpatterns = [
    path('reviews/<int:product_id>', ProductReviewsView.as_view(), name='product-reviews'),
    path('reviews', ReviewCreateView.as_view(), name='review-create'),
    path('reviews/<int:pk>', ReviewDetailView.as_view(), name='review-detail'),
]
