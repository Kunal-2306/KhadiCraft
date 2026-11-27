from django.urls import path
from .views import PublicBannersView

urlpatterns = [
    path('banners', PublicBannersView.as_view(), name='banners-public'),
]
