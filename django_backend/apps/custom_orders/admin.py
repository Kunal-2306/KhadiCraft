from django.contrib import admin
from .models import CustomOrder, CustomOrderStage


class StageInline(admin.TabularInline):
    model = CustomOrderStage
    extra = 0


@admin.register(CustomOrder)
class CustomOrderAdmin(admin.ModelAdmin):
    list_display = ('custom_order_number', 'user', 'style_type', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('custom_order_number', 'user__email')
    inlines = [StageInline]
