from django.urls import path
from .views import (
    AppointmentListCreateView, AppointmentDetailView,
    AppointmentCancelView, AppointmentRescheduleView,
    AvailableSlotsView,
)

urlpatterns = [
    path('appointments', AppointmentListCreateView.as_view(), name='appointment-list-create'),
    path('appointments/slots', AvailableSlotsView.as_view(), name='appointment-slots'),
    path('appointments/<int:pk>', AppointmentDetailView.as_view(), name='appointment-detail'),
    path('appointments/<int:pk>/cancel', AppointmentCancelView.as_view(), name='appointment-cancel'),
    path('appointments/<int:pk>/reschedule', AppointmentRescheduleView.as_view(), name='appointment-reschedule'),
]
