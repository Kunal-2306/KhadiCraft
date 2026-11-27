from django.urls import path
from .views import (
    TailorDashboardView, TailorAssignedOrdersView,
    TailorOrderDetailView, TailorUpdateStageView,
    TailorAddNoteView, TailorWorkloadView,
)

urlpatterns = [
    path('dashboard', TailorDashboardView.as_view(), name='tailor-dashboard'),
    path('assigned-orders', TailorAssignedOrdersView.as_view(), name='tailor-orders'),
    path('orders/<int:pk>', TailorOrderDetailView.as_view(), name='tailor-order-detail'),
    path('orders/<int:pk>/stage', TailorUpdateStageView.as_view(), name='tailor-order-stage'),
    path('orders/<int:pk>/notes', TailorAddNoteView.as_view(), name='tailor-order-notes'),
    path('workload', TailorWorkloadView.as_view(), name='tailor-workload'),
]
