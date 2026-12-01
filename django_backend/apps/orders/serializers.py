from rest_framework import serializers
from .models import Order, OrderItem
from apps.profiles.serializers import AddressSerializer


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            'id', 'product', 'variant',
            'product_name', 'variant_info', 'thumbnail',
            'quantity', 'price', 'total',
        ]


class OrderItemCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    variant_id = serializers.IntegerField(required=False, allow_null=True)
    quantity = serializers.IntegerField(min_value=1)


class OrderCreateSerializer(serializers.Serializer):
    shipping_address_id = serializers.IntegerField()
    payment_method = serializers.ChoiceField(
        choices=['cod', 'online', 'upi', 'bank_transfer', 'razorpay', 'razorpay_qr', 'youpi_upi']
    )
    notes = serializers.CharField(required=False, allow_blank=True)
    items = OrderItemCreateSerializer(many=True, min_length=1)


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    shipping_address = AddressSerializer(read_only=True)
    user_name = serializers.CharField(source='user.name', read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'status', 'payment_method', 'payment_status',
            'subtotal', 'shipping_cost', 'tax', 'total',
            'tracking_number', 'courier', 'estimated_delivery', 'delivered_at',
            'notes', 'admin_notes', 'items', 'shipping_address',
            'user', 'user_name', 'created_at', 'updated_at',
        ]
