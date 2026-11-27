from django.db import models
from django.conf import settings


class CustomOrder(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('confirmed', 'Confirmed'),
        ('fabric_selected', 'Fabric Selected'), ('measurement_received', 'Measurement Received'),
        ('cutting', 'Cutting'), ('stitching', 'Stitching'),
        ('finishing', 'Finishing'), ('quality_check', 'Quality Check'),
        ('ready', 'Ready'), ('dispatched', 'Dispatched'),
        ('delivered', 'Delivered'), ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='custom_orders'
    )
    assigned_tailor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='assigned_orders'
    )
    custom_order_number = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='pending')
    style_type = models.CharField(max_length=100)
    fabric_product_id = models.IntegerField(blank=True, null=True)
    fabric_name = models.CharField(max_length=200, blank=True, null=True)
    fabric_preference = models.TextField(blank=True, null=True)

    # Measurements (direct columns)
    chest = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    waist = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    hips = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    shoulder = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    shirt_length = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    pant_length = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    sleeve_length = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    neck = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    thigh = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    inseam = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)

    measurement_profile = models.ForeignKey(
        'profiles.MeasurementProfile', null=True, blank=True,
        on_delete=models.SET_NULL
    )
    measurements = models.TextField(blank=True, null=True)  # JSON fallback

    special_instructions = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    reference_images = models.JSONField(default=list)

    estimated_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    final_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    estimated_ready_date = models.DateField(blank=True, null=True)
    actual_ready_date = models.DateField(blank=True, null=True)

    admin_notes = models.TextField(blank=True, null=True)
    tailor_notes = models.TextField(blank=True, null=True)

    deleted_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'custom_orders'
        ordering = ['-created_at']

    def __str__(self):
        return self.custom_order_number


class CustomOrderStage(models.Model):
    STATUS_CHOICES = [('pending', 'Pending'), ('completed', 'Completed'), ('skipped', 'Skipped')]

    custom_order = models.ForeignKey(CustomOrder, on_delete=models.CASCADE, related_name='stages')
    stage = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    completed_at = models.DateTimeField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'custom_order_stages'
