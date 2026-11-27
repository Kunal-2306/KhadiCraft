from django.urls import path
from .views import (
    ProfileView, AvatarUploadView,
    AddressListCreateView, AddressDetailView, SetDefaultAddressView,
    MeasurementListCreateView, MeasurementDetailView, SetDefaultMeasurementView,
    NotificationListView, MarkNotificationReadView, MarkAllNotificationsReadView,
)

urlpatterns = [
    # Profile
    path('profile', ProfileView.as_view(), name='profile'),
    path('profile/avatar', AvatarUploadView.as_view(), name='profile-avatar'),

    # Addresses
    path('profile/addresses', AddressListCreateView.as_view(), name='address-list-create'),
    path('profile/addresses/<int:pk>', AddressDetailView.as_view(), name='address-detail'),
    path('profile/addresses/<int:pk>/default', SetDefaultAddressView.as_view(), name='address-set-default'),

    # Measurements
    path('measurements', MeasurementListCreateView.as_view(), name='measurement-list-create'),
    path('measurements/<int:pk>', MeasurementDetailView.as_view(), name='measurement-detail'),
    path('measurements/<int:pk>/default', SetDefaultMeasurementView.as_view(), name='measurement-set-default'),

    # Notifications
    path('notifications', NotificationListView.as_view(), name='notification-list'),
    path('notifications/<int:pk>/read', MarkNotificationReadView.as_view(), name='notification-read'),
    path('notifications/read-all', MarkAllNotificationsReadView.as_view(), name='notification-read-all'),
]
