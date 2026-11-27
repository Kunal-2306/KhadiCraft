from django.db import models
from django.conf import settings


class Review(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews'
    )
    product = models.ForeignKey(
        'products.Product', on_delete=models.CASCADE, related_name='reviews'
    )
    order = models.ForeignKey(
        'orders.Order', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='reviews'
    )
    rating = models.PositiveSmallIntegerField()  # 1–5
    title = models.CharField(max_length=300, blank=True, null=True)
    review = models.TextField(blank=True, null=True)
    images = models.JSONField(default=list, blank=True)
    is_approved = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    is_reported = models.BooleanField(default=False)
    admin_reply = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'reviews'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.name} → {self.product.name} ({self.rating}★)"
