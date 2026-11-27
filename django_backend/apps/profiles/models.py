from django.db import models
from django.conf import settings


class Address(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='addresses'
    )
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15)
    address_line1 = models.CharField(max_length=500)
    address_line2 = models.CharField(max_length=500, blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'addresses'

    def __str__(self):
        return f"{self.full_name} - {self.city}"


class MeasurementProfile(models.Model):
    UNIT_CHOICES = [('cm', 'Centimeters'), ('inch', 'Inches')]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='measurements'
    )
    profile_name = models.CharField(max_length=200, default='My Measurements')
    is_default = models.BooleanField(default=False)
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
    ankle = models.DecimalField(max_digits=5, decimal_places=1, blank=True, null=True)
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES, default='cm')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'measurement_profiles'

    def __str__(self):
        return f"{self.user.name} - {self.profile_name}"


class Notification(models.Model):
    TYPE_CHOICES = [
        ('order', 'Order'),
        ('custom', 'Custom Order'),
        ('general', 'General'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications'
    )
    title = models.CharField(max_length=300)
    message = models.TextField()
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='general')
    action_url = models.CharField(max_length=500, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.name}: {self.title}"
