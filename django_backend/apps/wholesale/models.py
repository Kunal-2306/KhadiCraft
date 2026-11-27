from django.db import models
from django.conf import settings


class WholesaleBuyer(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('approved', 'Approved'),
        ('rejected', 'Rejected'), ('suspended', 'Suspended'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='wholesale_buyer'
    )
    business_name = models.CharField(max_length=300)
    gst_number = models.CharField(max_length=50, blank=True, null=True)
    business_type = models.CharField(max_length=100, blank=True, null=True)
    contact_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    expected_monthly_value = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=15)
    products_interested = models.JSONField(default=list)
    notes = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    approved_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'wholesale_buyers'

    def __str__(self):
        return self.business_name


class WholesaleQuote(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('reviewed', 'Reviewed'),
        ('quoted', 'Quoted'), ('accepted', 'Accepted'),
        ('rejected', 'Rejected'), ('expired', 'Expired'),
    ]

    buyer = models.ForeignKey(WholesaleBuyer, on_delete=models.CASCADE, related_name='quotes')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wholesale_quotes'
    )
    quote_number = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    items = models.JSONField(default=list)
    delivery_location = models.CharField(max_length=300, blank=True)
    delivery_date = models.DateField(blank=True, null=True)
    valid_until = models.DateTimeField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'wholesale_quotes'
        ordering = ['-created_at']

    def __str__(self):
        return self.quote_number
