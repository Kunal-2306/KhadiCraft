from django.db import models
from django.conf import settings


class InventoryLog(models.Model):
    TYPE_CHOICES = [
        ('stock_in', 'Stock In'), ('stock_out', 'Stock Out'),
        ('adjustment', 'Adjustment'), ('damage', 'Damage'),
    ]

    product = models.ForeignKey(
        'products.Product', on_delete=models.CASCADE, related_name='inventory_logs'
    )
    variant = models.ForeignKey(
        'products.ProductVariant', null=True, blank=True,
        on_delete=models.SET_NULL
    )
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    quantity = models.IntegerField()
    stock_before = models.IntegerField()
    stock_after = models.IntegerField()
    reference_type = models.CharField(max_length=100, blank=True, null=True)
    reference_id = models.IntegerField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'inventory_logs'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.product.name} {self.type} qty={self.quantity}"
