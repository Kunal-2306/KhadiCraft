import hmac
import hashlib
import uuid
import requests
from django.conf import settings
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework import serializers

from apps.utils import success_response, error_response
from apps.orders.models import Order
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            'id', 'payment_reference', 'payment_method', 'amount',
            'status', 'gateway_order_id', 'gateway_payment_id',
            'paid_at', 'created_at',
        ]


class CreateRazorpayOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_id = request.data.get('order_id')
        try:
            order = Order.objects.get(id=order_id, user=request.user, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        amount_paise = int(order.total * 100)

        try:
            resp = requests.post(
                'https://api.razorpay.com/v1/orders',
                auth=(settings.RAZORPAY_KEY, settings.RAZORPAY_SECRET),
                json={
                    'amount': amount_paise,
                    'currency': 'INR',
                    'receipt': order.order_number,
                },
                timeout=10,
            )
            resp.raise_for_status()
            rzp_order = resp.json()
        except Exception as e:
            return error_response(f'Payment gateway error: {str(e)}', status=502)

        payment = Payment.objects.create(
            order=order,
            user=request.user,
            payment_reference=str(uuid.uuid4()),
            payment_method='razorpay',
            amount=order.total,
            gateway_order_id=rzp_order['id'],
        )

        return success_response({
            'razorpay_order_id': rzp_order['id'],
            'razorpay_key': settings.RAZORPAY_KEY,
            'amount': amount_paise,
            'currency': 'INR',
            'order_number': order.order_number,
            'payment_id': payment.id,
        })


class VerifyPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        razorpay_order_id = request.data.get('razorpay_order_id')
        razorpay_payment_id = request.data.get('razorpay_payment_id')
        razorpay_signature = request.data.get('razorpay_signature')

        if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
            return error_response('Missing payment details.', status=422)

        expected = hmac.new(
            settings.RAZORPAY_SECRET.encode(),
            f"{razorpay_order_id}|{razorpay_payment_id}".encode(),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected, razorpay_signature):
            return error_response('Payment verification failed. Invalid signature.', status=400)

        try:
            payment = Payment.objects.get(
                gateway_order_id=razorpay_order_id, user=request.user
            )
        except Payment.DoesNotExist:
            return error_response('Payment record not found.', status=404)

        payment.gateway_payment_id = razorpay_payment_id
        payment.status = 'paid'
        payment.paid_at = timezone.now()
        payment.gateway_response = request.data
        payment.save()

        if payment.order:
            payment.order.payment_status = 'paid'
            payment.order.payment_id = razorpay_payment_id
            payment.order.paid_at = timezone.now()
            payment.order.status = 'confirmed'
            payment.order.save(update_fields=['payment_status', 'payment_id', 'paid_at', 'status', 'updated_at'])

        return success_response(
            {'payment': PaymentSerializer(payment).data},
            'Payment verified successfully.'
        )


class PaymentHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payments = Payment.objects.filter(user=request.user)
        return success_response({'payments': PaymentSerializer(payments, many=True).data})
