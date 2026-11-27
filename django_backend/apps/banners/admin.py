from django.contrib import admin
from .models import Banner


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ('title', 'position', 'is_active', 'sort_order', 'start_date', 'end_date')
    list_filter = ('position', 'is_active')
