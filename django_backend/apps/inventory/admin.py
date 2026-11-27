from django.contrib import admin
from .models import InventoryLog


@admin.register(InventoryLog)
class InventoryLogAdmin(admin.ModelAdmin):
    list_display = ('product', 'type', 'quantity', 'stock_before', 'stock_after', 'created_by', 'created_at')
    list_filter = ('type',)
    readonly_fields = ('stock_before', 'stock_after', 'created_at')
