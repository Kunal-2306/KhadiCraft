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
