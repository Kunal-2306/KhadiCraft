from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_reference', 'user', 'amount', 'status', 'payment_method', 'paid_at')
    list_filter = ('status', 'payment_method')
    readonly_fields = ('payment_reference', 'gateway_response')
