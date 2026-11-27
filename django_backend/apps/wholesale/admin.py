from django.contrib import admin
from .models import WholesaleBuyer, WholesaleQuote


@admin.register(WholesaleBuyer)
class WholesaleBuyerAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'contact_name', 'city', 'status', 'created_at')
    list_filter = ('status',)


@admin.register(WholesaleQuote)
class WholesaleQuoteAdmin(admin.ModelAdmin):
    list_display = ('quote_number', 'buyer', 'total_amount', 'status', 'created_at')
    list_filter = ('status',)
