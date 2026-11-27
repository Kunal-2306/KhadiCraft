from datetime import date, timedelta
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework import serializers

from apps.utils import success_response, error_response
from .models import Appointment

HARDCODED_SLOTS = [
    '09:00', '09:30', '10:00', '10:30', '11:00', '11:30',
    '14:00', '14:30', '15:00', '15:30', '16:00', '16:30', '17:00',
]
MAX_PER_SLOT = 3


class AppointmentSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.name', read_only=True)

    class Meta:
        model = Appointment
        fields = [
            'id', 'purpose', 'type', 'appointment_date', 'time_slot',
            'status', 'notes', 'admin_notes', 'user', 'user_name',
            'assigned_staff', 'created_at',
        ]


class AppointmentCreateSerializer(serializers.Serializer):
    purpose = serializers.CharField(max_length=300)
    type = serializers.ChoiceField(
        choices=['shop_visit', 'home_visit', 'measurement', 'consultation', 'fabric_selection']
    )
    appointment_date = serializers.DateField()
    time_slot = serializers.ChoiceField(choices=HARDCODED_SLOTS)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_appointment_date(self, value):
        if value < date.today():
            raise serializers.ValidationError('Appointment date cannot be in the past.')
        return value


class AvailableSlotsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        appt_date_str = request.query_params.get('date')
        if not appt_date_str:
            return error_response('Date is required.', status=422)

        try:
            from datetime import datetime
            appt_date = datetime.strptime(appt_date_str, '%Y-%m-%d').date()
        except ValueError:
            return error_response('Invalid date format. Use YYYY-MM-DD.', status=422)

        booked = Appointment.objects.filter(
            appointment_date=appt_date,
            status__in=['pending', 'confirmed'],
            deleted_at__isnull=True,
        ).values_list('time_slot', flat=True)

        from collections import Counter
        booked_counts = Counter(booked)

        slots = []
        today = date.today()
        now_time = timezone.now().strftime('%H:%M')
        for slot in HARDCODED_SLOTS:
            count = booked_counts.get(slot, 0)
            is_past_today = appt_date == today and slot <= now_time
            slots.append({
                'time': slot,
                'available': count < MAX_PER_SLOT and not is_past_today,
                'remaining': max(0, MAX_PER_SLOT - count),
            })

        return success_response({'slots': slots, 'date': appt_date_str})


class AppointmentListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Appointment.objects.filter(user=request.user, deleted_at__isnull=True)
        return success_response({'appointments': AppointmentSerializer(qs, many=True).data})

    def post(self, request):
        ser = AppointmentCreateSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)
        d = ser.validated_data

        # Max 3 per slot
        booked = Appointment.objects.filter(
            appointment_date=d['appointment_date'],
            time_slot=d['time_slot'],
            status__in=['pending', 'confirmed'],
            deleted_at__isnull=True,
        ).count()
        if booked >= MAX_PER_SLOT:
            return error_response('This time slot is fully booked. Please choose another.', status=422)

        appt = Appointment.objects.create(user=request.user, **d)
        return success_response(
            {'appointment': AppointmentSerializer(appt).data},
            'Appointment booked.',
            201,
        )


class AppointmentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            appt = Appointment.objects.get(id=pk, user=request.user, deleted_at__isnull=True)
        except Appointment.DoesNotExist:
            return error_response('Appointment not found.', status=404)
        return success_response({'appointment': AppointmentSerializer(appt).data})


class AppointmentCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            appt = Appointment.objects.get(id=pk, user=request.user, deleted_at__isnull=True)
        except Appointment.DoesNotExist:
            return error_response('Appointment not found.', status=404)

        # 24h advance notice
        appt_dt = timezone.make_aware(
            timezone.datetime.combine(appt.appointment_date, timezone.datetime.strptime(appt.time_slot, '%H:%M').time())
        )
        if timezone.now() > appt_dt - timedelta(hours=24):
            return error_response('Cancellations require at least 24 hours notice.', status=422)

        appt.status = 'cancelled'
        appt.save(update_fields=['status', 'updated_at'])
        return success_response(message='Appointment cancelled.')


class AppointmentRescheduleView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            appt = Appointment.objects.get(id=pk, user=request.user, deleted_at__isnull=True)
        except Appointment.DoesNotExist:
            return error_response('Appointment not found.', status=404)

        new_date = request.data.get('appointment_date')
        new_slot = request.data.get('time_slot')
        if not new_date or not new_slot:
            return error_response('appointment_date and time_slot are required.', status=422)

        if new_slot not in HARDCODED_SLOTS:
            return error_response('Invalid time slot.', status=422)

        from datetime import datetime
        try:
            parsed_date = datetime.strptime(new_date, '%Y-%m-%d').date()
        except ValueError:
            return error_response('Invalid date format.', status=422)

        booked = Appointment.objects.filter(
            appointment_date=parsed_date,
            time_slot=new_slot,
            status__in=['pending', 'confirmed'],
            deleted_at__isnull=True,
        ).exclude(id=pk).count()
        if booked >= MAX_PER_SLOT:
            return error_response('That slot is fully booked.', status=422)

        appt.appointment_date = parsed_date
        appt.time_slot = new_slot
        appt.status = 'rescheduled'
        appt.save(update_fields=['appointment_date', 'time_slot', 'status', 'updated_at'])
        return success_response({'appointment': AppointmentSerializer(appt).data}, 'Rescheduled.')
