from django.db import models
from django.conf import settings


class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('paid', 'Paid'),
        ('failed', 'Failed'), ('refunded', 'Refunded'),
    ]

    order = models.ForeignKey(
        'orders.Order', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='payments'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payments'
    )
    payment_reference = models.CharField(max_length=200, unique=True)
    payment_method = models.CharField(max_length=50)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    gateway_order_id = models.CharField(max_length=200, blank=True, null=True)
    gateway_payment_id = models.CharField(max_length=200, blank=True, null=True)
    gateway_response = models.JSONField(default=dict, blank=True)
    refund_id = models.CharField(max_length=200, blank=True, null=True)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payments'
        ordering = ['-created_at']

    def __str__(self):
        return f"Payment {self.payment_reference} - {self.status}"


class WebhookDelivery(models.Model):
    """
    Deduplication table for YouPI-PG (and any other gateway) webhook deliveries.
    Store the delivery ID on first receipt; ignore duplicates.
    """
    delivery_id = models.CharField(max_length=200, unique=True)
    received_at = models.DateTimeField(auto_now_add=True)
    source = models.CharField(max_length=50, default='youpi')

    class Meta:
        db_table = 'webhook_deliveries'
        ordering = ['-received_at']

    def __str__(self):
        return f"WebhookDelivery {self.delivery_id} ({self.source})"


class RazorpayQRCode(models.Model):
    """Stores Razorpay Dynamic QR Code sessions and links them to Orders and Payments."""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('paid', 'Paid'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
        ('closed', 'Closed'),
        ('failed', 'Failed'),
    ]

    order = models.ForeignKey(
        'orders.Order', on_delete=models.CASCADE, related_name='razorpay_qrs'
    )
    payment = models.OneToOneField(
        Payment, null=True, blank=True, on_delete=models.SET_NULL, related_name='razorpay_qr'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='razorpay_qrs'
    )
    qr_id = models.CharField(max_length=200, unique=True)
    payment_amount = models.BigIntegerField(help_text='Amount in paise (INR * 100)')
    currency = models.CharField(max_length=10, default='INR')
    image_url = models.TextField(blank=True, default='')
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='active')
    close_by = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    razorpay_payment_id = models.CharField(max_length=200, blank=True, null=True)
    failure_reason = models.TextField(blank=True, default='')
    raw_response = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'razorpay_qr_codes'
        ordering = ['-created_at']

    def __str__(self):
        return f"RazorpayQR {self.qr_id} ({self.status})"
