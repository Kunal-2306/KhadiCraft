from django.db import models
from django.conf import settings


class TimeSlot(models.Model):
    slot_label = models.CharField(max_length=50)
    start_time = models.TimeField()
    end_time = models.TimeField()
    max_bookings = models.IntegerField(default=3)
    is_active = models.BooleanField(default=True)
    days_available = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'time_slots'

    def __str__(self):
        return self.slot_label


class Appointment(models.Model):
    TYPE_CHOICES = [
        ('shop_visit', 'Shop Visit'), ('home_visit', 'Home Visit'),
        ('measurement', 'Measurement'), ('consultation', 'Consultation'),
        ('fabric_selection', 'Fabric Selection'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('confirmed', 'Confirmed'),
        ('completed', 'Completed'), ('cancelled', 'Cancelled'),
        ('rescheduled', 'Rescheduled'), ('no_show', 'No Show'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='appointments'
    )
    assigned_staff = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='staff_appointments'
    )
    purpose = models.CharField(max_length=300)
    type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='consultation')
    appointment_date = models.DateField()
    time_slot = models.CharField(max_length=20)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True, null=True)
    admin_notes = models.TextField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'appointments'
        ordering = ['appointment_date', 'time_slot']

    def __str__(self):
        return f"{self.user.name} - {self.appointment_date} {self.time_slot}"
