from datetime import date
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework import serializers
from django.db.models import Q

from apps.utils import success_response


class BannerSerializer(serializers.ModelSerializer):
    class Meta:
        from apps.banners.models import Banner
        model = Banner
        fields = [
            'id', 'title', 'subtitle', 'image', 'link',
            'button_text', 'position', 'is_active', 'sort_order',
            'start_date', 'end_date',
        ]


class PublicBannersView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from apps.banners.models import Banner
        today = date.today()
        qs = Banner.objects.filter(
            is_active=True
        ).filter(
            Q(start_date__isnull=True) | Q(start_date__lte=today)
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=today)
        )

        grouped = {}
        for banner in qs:
            grouped.setdefault(banner.position, []).append(
                BannerSerializer(banner).data
            )

        return success_response({'banners': grouped})
