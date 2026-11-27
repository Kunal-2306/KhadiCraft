from django.contrib import admin
from .models import Setting


@admin.register(Setting)
class SettingAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'group', 'type')
    list_filter = ('group',)
    search_fields = ('key', 'label')
