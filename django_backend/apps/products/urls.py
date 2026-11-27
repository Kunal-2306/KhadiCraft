from django.urls import path
from .views import (
    ProductListView, ProductDetailView,
    CategoryListView, CategoryProductsView,
    FabricTypeListView,
)

urlpatterns = [
    path('products', ProductListView.as_view(), name='product-list'),
    path('products/<slug:slug>', ProductDetailView.as_view(), name='product-detail'),
    path('categories', CategoryListView.as_view(), name='category-list'),
    path('categories/<slug:slug>', CategoryProductsView.as_view(), name='category-products'),
    path('fabric-types', FabricTypeListView.as_view(), name='fabric-types'),
]
