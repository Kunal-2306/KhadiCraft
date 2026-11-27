from django.utils import timezone
from rest_framework.views import APIView

from apps.permissions import IsTailor
from apps.utils import success_response, error_response
from apps.custom_orders.models import CustomOrder, CustomOrderStage
from apps.custom_orders.serializers import CustomOrderSerializer
from apps.profiles.models import Notification

STAGE_ORDER = [
    'pending', 'confirmed', 'fabric_selected', 'measurement_received',
    'cutting', 'stitching', 'finishing', 'quality_check',
    'ready', 'dispatched', 'delivered',
]

NOTIFY_STAGES = {
    'cutting': 'Your order is now being cut.',
    'stitching': 'Your order is now being stitched.',
    'finishing': 'Your order is in the finishing stage.',
    'quality_check': 'Your order is undergoing quality check.',
    'ready': 'Your custom order is ready! We will dispatch it soon.',
}


class TailorDashboardView(APIView):
    permission_classes = [IsTailor]

    def get(self, request):
        assigned = CustomOrder.objects.filter(
            assigned_tailor=request.user, deleted_at__isnull=True
        )
        return success_response({
            'total_assigned': assigned.count(),
            'pending': assigned.filter(status='pending').count(),
            'in_progress': assigned.filter(
                status__in=['cutting', 'stitching', 'finishing', 'quality_check']
            ).count(),
            'completed': assigned.filter(status__in=['ready', 'delivered']).count(),
        })


class TailorAssignedOrdersView(APIView):
    permission_classes = [IsTailor]

    def get(self, request):
        orders = CustomOrder.objects.filter(
            assigned_tailor=request.user, deleted_at__isnull=True
        ).exclude(status__in=['delivered', 'cancelled']).order_by('estimated_ready_date')
        return success_response({'orders': CustomOrderSerializer(orders, many=True).data})


class TailorOrderDetailView(APIView):
    permission_classes = [IsTailor]

    def get(self, request, pk):
        try:
            order = CustomOrder.objects.prefetch_related('stages').get(
                id=pk, assigned_tailor=request.user, deleted_at__isnull=True
            )
        except CustomOrder.DoesNotExist:
            return error_response('Order not found.', status=404)
        return success_response({'order': CustomOrderSerializer(order).data})


class TailorUpdateStageView(APIView):
    permission_classes = [IsTailor]

    def put(self, request, pk):
        try:
            order = CustomOrder.objects.get(
                id=pk, assigned_tailor=request.user, deleted_at__isnull=True
            )
        except CustomOrder.DoesNotExist:
            return error_response('Order not found.', status=404)

        new_stage = request.data.get('stage')
        if not new_stage or new_stage not in STAGE_ORDER:
            return error_response('Invalid stage.', status=422)

        current_idx = STAGE_ORDER.index(order.status) if order.status in STAGE_ORDER else 0
        new_idx = STAGE_ORDER.index(new_stage)

        if new_idx <= current_idx:
            return error_response('Stage can only move forward.', status=422)

        order.status = new_stage
        if new_stage == 'ready':
            order.actual_ready_date = timezone.now().date()
        order.save(update_fields=['status', 'actual_ready_date', 'updated_at'])

        CustomOrderStage.objects.update_or_create(
            custom_order=order, stage=new_stage,
            defaults={'status': 'completed', 'completed_at': timezone.now()}
        )

        if new_stage in NOTIFY_STAGES:
            Notification.objects.create(
                user=order.user,
                title=f'Custom Order Update: {order.custom_order_number}',
                message=NOTIFY_STAGES[new_stage],
                type='custom',
                action_url=f'/custom-orders/{order.custom_order_number}',
            )

        return success_response({'order': CustomOrderSerializer(order).data}, 'Stage updated.')


class TailorAddNoteView(APIView):
    permission_classes = [IsTailor]

    def post(self, request, pk):
        try:
            order = CustomOrder.objects.get(
                id=pk, assigned_tailor=request.user, deleted_at__isnull=True
            )
        except CustomOrder.DoesNotExist:
            return error_response('Order not found.', status=404)

        note = request.data.get('note', '').strip()
        if not note:
            return error_response('Note cannot be empty.', status=422)

        timestamp = timezone.now().strftime('%Y-%m-%d %H:%M')
        existing = order.tailor_notes or ''
        order.tailor_notes = f"{existing}\n[{timestamp}] {note}".strip()
        order.save(update_fields=['tailor_notes', 'updated_at'])
        return success_response(message='Note added.')


class TailorWorkloadView(APIView):
    permission_classes = [IsTailor]

    def get(self, request):
        orders = CustomOrder.objects.filter(
            assigned_tailor=request.user,
            deleted_at__isnull=True,
        ).exclude(status__in=['delivered', 'cancelled'])

        from collections import Counter
        status_counts = Counter(o.status for o in orders)
        return success_response({
            'active_orders': orders.count(),
            'by_stage': dict(status_counts),
        })
