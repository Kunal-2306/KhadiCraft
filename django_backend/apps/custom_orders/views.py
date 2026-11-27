import json
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from apps.utils import success_response, error_response, generate_custom_order_number, upload_file
from .models import CustomOrder, CustomOrderStage
from .serializers import CustomOrderSerializer, CustomOrderCreateSerializer


STAGES = [
    'pending', 'confirmed', 'fabric_selected', 'measurement_received',
    'cutting', 'stitching', 'finishing', 'quality_check',
    'ready', 'dispatched', 'delivered',
]


class CustomOrderListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = CustomOrder.objects.filter(user=request.user, deleted_at__isnull=True)
        return success_response({'custom_orders': CustomOrderSerializer(qs, many=True).data})

    def post(self, request):
        ser = CustomOrderCreateSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)
        d = ser.validated_data

        measurement_profile = None
        if d.get('measurement_profile_id'):
            from apps.profiles.models import MeasurementProfile
            try:
                measurement_profile = MeasurementProfile.objects.get(
                    id=d['measurement_profile_id'], user=request.user
                )
            except MeasurementProfile.DoesNotExist:
                return error_response('Measurement profile not found.', status=404)

        order = CustomOrder.objects.create(
            user=request.user,
            custom_order_number=generate_custom_order_number(),
            measurement_profile=measurement_profile,
            **{k: v for k, v in d.items() if k != 'measurement_profile_id'},
        )

        CustomOrderStage.objects.create(
            custom_order=order,
            stage='pending',
            status='completed',
        )

        return success_response(
            {'custom_order': CustomOrderSerializer(order).data},
            'Custom order placed.',
            201,
        )


class CustomOrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, number):
        try:
            order = CustomOrder.objects.prefetch_related('stages').get(
                custom_order_number=number, user=request.user, deleted_at__isnull=True
            )
        except CustomOrder.DoesNotExist:
            return error_response('Custom order not found.', status=404)
        return success_response({'custom_order': CustomOrderSerializer(order).data})


class CustomOrderCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            order = CustomOrder.objects.get(id=pk, user=request.user, deleted_at__isnull=True)
        except CustomOrder.DoesNotExist:
            return error_response('Custom order not found.', status=404)

        if order.status not in ('pending', 'confirmed'):
            return error_response('This order cannot be cancelled.', status=422)

        order.status = 'cancelled'
        order.save(update_fields=['status', 'updated_at'])
        return success_response(message='Custom order cancelled.')


class UploadReferenceView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            order = CustomOrder.objects.get(id=pk, user=request.user, deleted_at__isnull=True)
        except CustomOrder.DoesNotExist:
            return error_response('Custom order not found.', status=404)

        images = request.FILES.getlist('images')
        if not images:
            return error_response('No images provided.', status=422)

        current = order.reference_images or []
        if len(current) + len(images) > 3:
            return error_response('Maximum 3 reference images allowed.', status=422)

        for img in images:
            path = upload_file(img, 'custom-orders/references')
            current.append({'path': path, 'original_name': img.name})

        order.reference_images = current
        order.save(update_fields=['reference_images', 'updated_at'])
        return success_response(
            {'reference_images': order.reference_images},
            'Images uploaded.'
        )
