from rest_framework import serializers
from .models import CustomOrder, CustomOrderStage


class CustomOrderStageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomOrderStage
        fields = ['id', 'stage', 'status', 'completed_at', 'notes']


class CustomOrderSerializer(serializers.ModelSerializer):
    stages = CustomOrderStageSerializer(many=True, read_only=True)

    class Meta:
        model = CustomOrder
        fields = [
            'id', 'custom_order_number', 'status', 'style_type',
            'fabric_name', 'fabric_preference', 'fabric_product_id',
            'chest', 'waist', 'hips', 'shoulder', 'shirt_length',
            'pant_length', 'sleeve_length', 'neck', 'thigh', 'inseam',
            'special_instructions', 'notes',
            'reference_images', 'estimated_price', 'final_price',
            'estimated_ready_date', 'actual_ready_date',
            'assigned_tailor', 'tailor_notes',
            'stages', 'created_at', 'updated_at',
        ]


class CustomOrderCreateSerializer(serializers.Serializer):
    style_type = serializers.CharField(max_length=100)
    fabric_name = serializers.CharField(required=False, allow_blank=True)
    fabric_product_id = serializers.IntegerField(required=False, allow_null=True)
    fabric_preference = serializers.CharField(required=False, allow_blank=True)
    measurement_profile_id = serializers.IntegerField(required=False, allow_null=True)
    chest = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    waist = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    hips = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    shoulder = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    shirt_length = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    pant_length = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    sleeve_length = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    neck = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    thigh = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    inseam = serializers.DecimalField(max_digits=5, decimal_places=1, required=False, allow_null=True)
    special_instructions = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
