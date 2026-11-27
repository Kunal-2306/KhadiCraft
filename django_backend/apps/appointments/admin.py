from django.contrib import admin
from .models import Appointment, TimeSlot


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'appointment_date', 'time_slot', 'type', 'status')
    list_filter = ('status', 'type')
    search_fields = ('user__email', 'purpose')


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ('slot_label', 'start_time', 'end_time', 'max_bookings', 'is_active')
