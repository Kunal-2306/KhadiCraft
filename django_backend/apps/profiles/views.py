from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.conf import settings

from apps.utils import success_response, error_response, upload_file
from apps.authentication.serializers import UserSerializer
from .models import Address, MeasurementProfile, Notification
from .serializers import AddressSerializer, MeasurementProfileSerializer, NotificationSerializer


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success_response({'profile': UserSerializer(request.user, context={'request': request}).data})

    def put(self, request):
        user = request.user
        allowed = ['name', 'phone']
        for field in allowed:
            if field in request.data:
                setattr(user, field, request.data[field])
        user.save()
        return success_response(
            {'profile': UserSerializer(user, context={'request': request}).data},
            'Profile updated.'
        )


class AvatarUploadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        file = request.FILES.get('avatar')
        if not file:
            return error_response('No file provided.', status=422)

        from django.core.files.storage import default_storage
        if request.user.avatar:
            try:
                default_storage.delete(request.user.avatar)
            except Exception:
                pass  # S3 or missing file — non-fatal

        rel_path = upload_file(file, 'avatars')
        request.user.avatar = rel_path
        request.user.save(update_fields=['avatar'])
        avatar_url = default_storage.url(rel_path)
        return success_response(
            {'avatar_url': avatar_url},
            'Avatar updated.'
        )


class AddressListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        addresses = Address.objects.filter(user=request.user)
        return success_response({'addresses': AddressSerializer(addresses, many=True).data})

    def post(self, request):
        ser = AddressSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)
        address = ser.save(user=request.user)
        if address.is_default:
            Address.objects.filter(user=request.user).exclude(id=address.id).update(is_default=False)
        return success_response(
            {'address': AddressSerializer(address).data}, 'Address added.', 201
        )


class AddressDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_address(self, request, pk):
        try:
            return Address.objects.get(id=pk, user=request.user)
        except Address.DoesNotExist:
            return None

    def put(self, request, pk):
        address = self._get_address(request, pk)
        if not address:
            return error_response('Address not found.', status=404)
        ser = AddressSerializer(address, data=request.data, partial=True)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)
        ser.save()
        if address.is_default:
            Address.objects.filter(user=request.user).exclude(id=pk).update(is_default=False)
        return success_response({'address': ser.data}, 'Address updated.')

    def delete(self, request, pk):
        address = self._get_address(request, pk)
        if not address:
            return error_response('Address not found.', status=404)

        # Block deletion if used in active orders
        from apps.orders.models import Order
        active_statuses = ('pending', 'confirmed', 'processing', 'ready', 'dispatched')
        if Order.objects.filter(shipping_address=address, status__in=active_statuses).exists():
            return error_response('Cannot delete address used in an active order.', status=422)

        address.delete()
        return success_response(message='Address deleted.')


class SetDefaultAddressView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            address = Address.objects.get(id=pk, user=request.user)
        except Address.DoesNotExist:
            return error_response('Address not found.', status=404)

        Address.objects.filter(user=request.user).update(is_default=False)
        address.is_default = True
        address.save(update_fields=['is_default'])
        return success_response(message='Default address updated.')


class MeasurementListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profiles = MeasurementProfile.objects.filter(user=request.user)
        return success_response({'measurements': MeasurementProfileSerializer(profiles, many=True).data})

    def post(self, request):
        ser = MeasurementProfileSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)
        profile = ser.save(user=request.user)
        if profile.is_default:
            MeasurementProfile.objects.filter(user=request.user).exclude(id=profile.id).update(is_default=False)
        return success_response(
            {'measurement': MeasurementProfileSerializer(profile).data}, 'Created.', 201
        )


class MeasurementDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, pk):
        try:
            return MeasurementProfile.objects.get(id=pk, user=request.user)
        except MeasurementProfile.DoesNotExist:
            return None

    def put(self, request, pk):
        profile = self._get(request, pk)
        if not profile:
            return error_response('Measurement not found.', status=404)
        ser = MeasurementProfileSerializer(profile, data=request.data, partial=True)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)
        ser.save()
        return success_response({'measurement': ser.data}, 'Updated.')

    def delete(self, request, pk):
        profile = self._get(request, pk)
        if not profile:
            return error_response('Measurement not found.', status=404)

        from apps.custom_orders.models import CustomOrder
        if CustomOrder.objects.filter(
            measurement_profile=profile,
            status__in=['pending', 'confirmed', 'cutting', 'stitching', 'finishing']
        ).exists():
            return error_response('Cannot delete a profile used in an active custom order.', status=422)

        profile.delete()
        return success_response(message='Measurement deleted.')


class SetDefaultMeasurementView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            profile = MeasurementProfile.objects.get(id=pk, user=request.user)
        except MeasurementProfile.DoesNotExist:
            return error_response('Measurement not found.', status=404)

        MeasurementProfile.objects.filter(user=request.user).update(is_default=False)
        profile.is_default = True
        profile.save(update_fields=['is_default'])
        return success_response(message='Default measurement updated.')


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifs = Notification.objects.filter(user=request.user)
        return success_response({
            'notifications': NotificationSerializer(notifs, many=True).data,
            'unread_count': notifs.filter(is_read=False).count(),
        })


class MarkNotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            notif = Notification.objects.get(id=pk, user=request.user)
        except Notification.DoesNotExist:
            return error_response('Notification not found.', status=404)
        notif.is_read = True
        notif.save(update_fields=['is_read'])
        return success_response(message='Marked as read.')


class MarkAllNotificationsReadView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return success_response(message='All notifications marked as read.')
