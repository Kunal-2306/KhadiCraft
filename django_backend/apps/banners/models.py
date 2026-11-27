from django.db import models


class Banner(models.Model):
    POSITION_CHOICES = [
        ('home', 'Home'), ('shop', 'Shop'),
        ('category', 'Category'), ('product', 'Product'),
    ]

    title = models.CharField(max_length=300)
    subtitle = models.CharField(max_length=500, blank=True, null=True)
    image = models.CharField(max_length=500, blank=True, null=True)
    link = models.CharField(max_length=500, blank=True, null=True)
    button_text = models.CharField(max_length=100, blank=True, null=True)
    position = models.CharField(max_length=20, choices=POSITION_CHOICES, default='home')
    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'banners'
        ordering = ['sort_order']

    def __str__(self):
        return self.title
