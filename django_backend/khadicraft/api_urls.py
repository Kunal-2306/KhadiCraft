from django.urls import path, include
from django.conf import settings

urlpatterns = [
    # Auth
    path('auth/', include('apps.authentication.urls')),

    # Public product & catalog
    path('', include('apps.products.urls')),
    path('', include('apps.banners.urls')),
    path('', include('apps.reviews.urls')),
    path('', include('apps.settings.urls')),

    # Chatbot
    path('', include('apps.chatbot.urls')),

    # Wholesale (public apply)
    path('', include('apps.wholesale.urls')),

    # Customer authenticated
    path('', include('apps.profiles.urls')),
    path('', include('apps.orders.urls')),
    path('', include('apps.custom_orders.urls')),
    path('', include('apps.appointments.urls')),
    path('', include('apps.payments.urls')),
    path('', include('apps.notifications.urls')),

    # Admin
    path('admin/', include('apps.admin_panel.urls')),

    # Tailor
    path('tailor/', include('apps.tailor.urls')),
]

# Debug-only routes — never exposed in production
if settings.DEBUG:
    urlpatterns += [
        path('debug/', include('apps.debug_tools.urls')),
    ]
