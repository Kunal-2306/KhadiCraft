from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework import serializers

from apps.utils import success_response
from .models import Setting

PRIVATE_KEYS = {'payment.razorpay_key', 'payment.razorpay_secret'}


class SettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Setting
        fields = ['key', 'value', 'group', 'type', 'label']


class PublicSettingsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        settings_qs = Setting.objects.exclude(key__in=PRIVATE_KEYS)
        grouped = {}
        for s in settings_qs:
            grouped.setdefault(s.group, {})[s.key] = s.value
        return success_response({'settings': grouped})
