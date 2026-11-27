from rest_framework import serializers
from .models import Address, MeasurementProfile, Notification
from apps.authentication.serializers import UserSerializer


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = [
            'id', 'full_name', 'phone', 'address_line1', 'address_line2',
            'city', 'state', 'pincode', 'is_default',
        ]


class MeasurementProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = MeasurementProfile
        fields = [
            'id', 'profile_name', 'is_default', 'unit',
            'chest', 'waist', 'hips', 'shoulder',
            'shirt_length', 'pant_length', 'sleeve_length',
            'neck', 'thigh', 'inseam', 'ankle', 'notes',
            'created_at', 'updated_at',
        ]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'title', 'message', 'type', 'action_url', 'is_read', 'created_at']
