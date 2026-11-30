"""
Admin Panel Views — all protected by IsAdminOrStaff permission.
"""
import csv
from datetime import date, timedelta
from django.utils import timezone
from django.db.models import Sum, Count, Avg, Q
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework import serializers

from apps.permissions import IsAdminOrStaff, IsAdmin
from apps.utils import success_response, error_response, upload_file
from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from apps.products.models import Product, Category, FabricType, ProductVariant, ProductImage
from apps.products.serializers import (
    ProductListSerializer, ProductDetailSerializer,
    CategorySerializer, FabricTypeSerializer, ProductVariantSerializer,
)
from apps.orders.models import Order, OrderItem
from apps.orders.serializers import OrderSerializer
from apps.custom_orders.models import CustomOrder, CustomOrderStage
from apps.custom_orders.serializers import CustomOrderSerializer
from apps.appointments.models import Appointment, TimeSlot
from apps.appointments.views import AppointmentSerializer
from apps.reviews.models import Review
from apps.reviews.views import ReviewSerializer
from apps.wholesale.models import WholesaleBuyer, WholesaleQuote
from apps.wholesale.views import BuyerSerializer, QuoteSerializer
from apps.inventory.models import InventoryLog
from apps.banners.models import Banner
from apps.banners.views import BannerSerializer
from apps.settings.models import Setting
from apps.settings.views import SettingSerializer
from apps.profiles.models import Notification
from rest_framework.pagination import PageNumberPagination


# ── Dashboard ─────────────────────────────────────────────────

class AdminDashboardView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        today = date.today()
        orders_today = Order.objects.filter(created_at__date=today, deleted_at__isnull=True)
        revenue_today = orders_today.aggregate(total=Sum('total'))['total'] or 0

        monthly = []
        for i in range(11, -1, -1):
            d = today.replace(day=1) - timedelta(days=1) * (i * 30)
            m_orders = Order.objects.filter(
                created_at__year=d.year, created_at__month=d.month, deleted_at__isnull=True
            )
            monthly.append({
                'month': d.strftime('%b %Y'),
                'orders': m_orders.count(),
                'revenue': float(m_orders.aggregate(total=Sum('total'))['total'] or 0),
            })

        status_breakdown = {}
        for s, _ in Order.STATUS_CHOICES:
            status_breakdown[s] = Order.objects.filter(status=s, deleted_at__isnull=True).count()

        return success_response({
            'today': {
                'orders': orders_today.count(),
                'revenue': float(revenue_today),
            },
            'monthly_chart': monthly,
            'order_status_breakdown': status_breakdown,
            'low_stock_count': Product.objects.filter(
                stock__gt=0, stock__lte=5, is_active=True, deleted_at__isnull=True
            ).count(),
            'out_of_stock_count': Product.objects.filter(
                stock=0, is_active=True, deleted_at__isnull=True
            ).count(),
            'upcoming_appointments': AppointmentSerializer(
                Appointment.objects.filter(
                    appointment_date__gte=today, status__in=['pending', 'confirmed'],
                    deleted_at__isnull=True,
                ).order_by('appointment_date', 'time_slot')[:5],
                many=True,
            ).data,
            'recent_orders': OrderSerializer(
                Order.objects.filter(deleted_at__isnull=True)[:5], many=True
            ).data,
        })


# ── Products ──────────────────────────────────────────────────

class AdminProductListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        qs = Product.objects.select_related('category', 'fabric_type')
        search = request.query_params.get('search')
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(sku__icontains=search))
        with_trashed = request.query_params.get('with_trashed')
        if not with_trashed:
            qs = qs.filter(deleted_at__isnull=True)
        pager = PageNumberPagination(); pager.page_size = 20
        page = pager.paginate_queryset(qs, request)
        return success_response({'products': ProductListSerializer(page, many=True, context={'request': request}).data})

    def post(self, request):
        import uuid as uuid_lib
        from django.utils.text import slugify
        data = request.data.copy()
        name = data.get('name', '')
        slug = slugify(name)
        # Ensure unique slug
        base_slug = slug
        counter = 1
        while Product.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        data['slug'] = slug
        allowed = [
            'category_id', 'fabric_type_id', 'name', 'slug', 'sku', 'short_description', 'description',
            'price', 'sale_price', 'cost_price', 'stock', 'low_stock_alert', 'weight', 'unit', 'product_type',
            'is_active', 'is_featured', 'is_custom_available', 'is_wholesale_available',
            'wholesale_min_qty', 'wholesale_price', 'tags', 'meta_title', 'meta_description',
        ]
        kwargs = {k: data[k] for k in allowed if k in data}
        if 'category_id' in kwargs:
            kwargs['category_id'] = int(kwargs['category_id'])
        if 'fabric_type_id' in kwargs:
            kwargs['fabric_type_id'] = int(kwargs['fabric_type_id'])
        product = Product.objects.create(**kwargs)
        return success_response({'product': ProductDetailSerializer(product, context={'request': request}).data}, 'Product created.', 201)


class AdminProductDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def _get(self, pk):
        try:
            return Product.objects.get(id=pk)
        except Product.DoesNotExist:
            return None

    def get(self, request, pk):
        p = self._get(pk)
        if not p:
            return error_response('Product not found.', status=404)
        return success_response({'product': ProductDetailSerializer(p, context={'request': request}).data})

    def put(self, request, pk):
        p = self._get(pk)
        if not p:
            return error_response('Product not found.', status=404)
        allowed = ['name', 'short_description', 'description', 'price', 'sale_price', 'cost_price',
                   'stock', 'low_stock_alert', 'product_type', 'unit',
                   'is_active', 'is_featured', 'is_custom_available', 'is_wholesale_available',
                   'wholesale_min_qty', 'wholesale_price', 'tags', 'meta_title', 'meta_description',
                   'category_id', 'fabric_type_id']
        for f in allowed:
            if f in request.data:
                setattr(p, f, request.data[f])
        p.save()
        return success_response({'product': ProductDetailSerializer(p, context={'request': request}).data}, 'Updated.')

    def delete(self, request, pk):
        p = self._get(pk)
        if not p:
            return error_response('Product not found.', status=404)
        p.deleted_at = timezone.now()
        p.save(update_fields=['deleted_at'])
        return success_response(message='Product deleted.')


class AdminProductImagesView(APIView):
    permission_classes = [IsAdminOrStaff]

    def post(self, request, pk):
        try:
            product = Product.objects.get(id=pk)
        except Product.DoesNotExist:
            return error_response('Product not found.', status=404)
        images = request.FILES.getlist('images')
        for img in images:
            path = upload_file(img, 'products')
            ProductImage.objects.create(product=product, image_path=path)
        return success_response(message='Images uploaded.')

    def delete(self, request, pk, img_id):
        try:
            img = ProductImage.objects.get(id=img_id, product_id=pk)
        except ProductImage.DoesNotExist:
            return error_response('Image not found.', status=404)
        from django.core.files.storage import default_storage
        try:
            default_storage.delete(img.image_path)
        except Exception:
            pass  # Non-fatal — file may not exist on storage
        img.delete()
        return success_response(message='Image deleted.')


class AdminProductVariantsView(APIView):
    permission_classes = [IsAdminOrStaff]

    def post(self, request, pk):
        try:
            product = Product.objects.get(id=pk)
        except Product.DoesNotExist:
            return error_response('Product not found.', status=404)
        variant = ProductVariant.objects.create(product=product, **{
            k: request.data[k] for k in ['size', 'color', 'color_hex', 'sku', 'stock', 'price']
            if k in request.data
        })
        return success_response({'variant': ProductVariantSerializer(variant).data}, 'Variant added.', 201)


class AdminProductVariantDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk, vid):
        try:
            variant = ProductVariant.objects.get(id=vid, product_id=pk)
        except ProductVariant.DoesNotExist:
            return error_response('Variant not found.', status=404)
        for f in ['size', 'color', 'color_hex', 'sku', 'stock', 'price', 'is_active']:
            if f in request.data:
                setattr(variant, f, request.data[f])
        variant.save()
        return success_response({'variant': ProductVariantSerializer(variant).data}, 'Updated.')

    def delete(self, request, pk, vid):
        try:
            variant = ProductVariant.objects.get(id=vid, product_id=pk)
        except ProductVariant.DoesNotExist:
            return error_response('Variant not found.', status=404)
        variant.delete()
        return success_response(message='Variant deleted.')


class AdminProductStockView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            product = Product.objects.get(id=pk)
        except Product.DoesNotExist:
            return error_response('Product not found.', status=404)
        qty = int(request.data.get('quantity', 0))
        adj_type = request.data.get('type', 'adjustment')
        notes = request.data.get('notes', '')

        stock_before = product.stock
        if adj_type == 'stock_in':
            product.stock += qty
        elif adj_type == 'stock_out':
            product.stock = max(0, product.stock - qty)
        else:
            product.stock = qty
        product.save(update_fields=['stock'])

        InventoryLog.objects.create(
            product=product, type=adj_type, quantity=qty,
            stock_before=stock_before, stock_after=product.stock,
            notes=notes, created_by=request.user,
        )
        return success_response({'stock': product.stock}, 'Stock updated.')


class AdminProductToggleView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            product = Product.objects.get(id=pk)
        except Product.DoesNotExist:
            return error_response('Product not found.', status=404)
        product.is_active = not product.is_active
        product.save(update_fields=['is_active'])
        return success_response({'is_active': product.is_active}, 'Toggled.')


class AdminProductFeaturedView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            product = Product.objects.get(id=pk)
        except Product.DoesNotExist:
            return error_response('Product not found.', status=404)
        product.is_featured = not product.is_featured
        product.save(update_fields=['is_featured'])
        return success_response({'is_featured': product.is_featured}, 'Toggled.')


class AdminProductBulkView(APIView):
    permission_classes = [IsAdminOrStaff]

    def post(self, request):
        return self._handle(request)

    def put(self, request):
        return self._handle(request)

    def _handle(self, request):
        ids = request.data.get('ids', [])
        action = request.data.get('action', '')
        qs = Product.objects.filter(id__in=ids)
        if action == 'activate':
            qs.update(is_active=True)
        elif action == 'deactivate':
            qs.update(is_active=False)
        elif action == 'feature':
            qs.update(is_featured=True)
        elif action == 'unfeature':
            qs.update(is_featured=False)
        elif action == 'delete':
            qs.update(deleted_at=timezone.now())
        else:
            return error_response('Unknown action.', status=422)
        return success_response(message=f'Bulk action {action} applied to {qs.count()} products.')


# ── Categories ────────────────────────────────────────────────

class AdminCategoryListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        cats = Category.objects.all()
        return success_response({'categories': CategorySerializer(cats, many=True).data})

    def post(self, request):
        from django.utils.text import slugify
        name = request.data.get('name', '')
        slug = request.data.get('slug', slugify(name))
        base = slug
        c = 1
        while Category.objects.filter(slug=slug).exists():
            slug = f"{base}-{c}"; c += 1
        cat = Category.objects.create(
            name=name, slug=slug,
            parent_id=request.data.get('parent_id'),
            description=request.data.get('description', ''),
            is_active=request.data.get('is_active', True),
            show_in_menu=request.data.get('show_in_menu', True),
            sort_order=request.data.get('sort_order', 0),
        )
        return success_response({'category': CategorySerializer(cat).data}, 'Created.', 201)


class AdminCategoryDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            cat = Category.objects.get(id=pk)
        except Category.DoesNotExist:
            return error_response('Category not found.', status=404)
        for f in ['name', 'description', 'is_active', 'show_in_menu', 'sort_order']:
            if f in request.data:
                setattr(cat, f, request.data[f])
        cat.save()
        return success_response({'category': CategorySerializer(cat).data}, 'Updated.')

    def delete(self, request, pk):
        try:
            cat = Category.objects.get(id=pk)
        except Category.DoesNotExist:
            return error_response('Category not found.', status=404)
        cat.delete()
        return success_response(message='Category deleted.')


class AdminCategoryToggleView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            cat = Category.objects.get(id=pk)
        except Category.DoesNotExist:
            return error_response('Category not found.', status=404)
        cat.is_active = not cat.is_active
        cat.save(update_fields=['is_active'])
        return success_response({'is_active': cat.is_active}, 'Toggled.')


# ── Orders ────────────────────────────────────────────────────

class AdminOrderListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        qs = Order.objects.filter(deleted_at__isnull=True).select_related('user', 'shipping_address')
        status = request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        pager = PageNumberPagination(); pager.page_size = 20
        page = pager.paginate_queryset(qs, request)
        return success_response({'orders': OrderSerializer(page, many=True).data})


class AdminOrderDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request, pk):
        try:
            order = Order.objects.prefetch_related('items').get(id=pk, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)
        return success_response({'order': OrderSerializer(order).data})


class AdminOrderStatusView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            order = Order.objects.get(id=pk, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)
        new_status = request.data.get('status')
        if new_status not in dict(Order.STATUS_CHOICES):
            return error_response('Invalid status.', status=422)
        order.status = new_status
        if new_status == 'delivered':
            order.delivered_at = timezone.now()
        order.save(update_fields=['status', 'delivered_at', 'updated_at'])
        Notification.objects.create(
            user=order.user,
            title=f'Order {order.order_number} Updated',
            message=f'Your order status has been updated to: {new_status.title()}.',
            type='order',
        )
        return success_response({'status': order.status}, 'Status updated.')


class AdminOrderPaymentStatusView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            order = Order.objects.get(id=pk, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)
        order.payment_status = request.data.get('payment_status', order.payment_status)
        order.save(update_fields=['payment_status', 'updated_at'])
        return success_response({'payment_status': order.payment_status}, 'Payment status updated.')


class AdminOrderTrackingView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            order = Order.objects.get(id=pk, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)
        order.tracking_number = request.data.get('tracking_number', order.tracking_number)
        order.courier = request.data.get('courier', order.courier)
        order.estimated_delivery = request.data.get('estimated_delivery', order.estimated_delivery)
        order.save(update_fields=['tracking_number', 'courier', 'estimated_delivery', 'updated_at'])
        Notification.objects.create(
            user=order.user,
            title='Order Shipped!',
            message=f'Your order {order.order_number} has been dispatched. Tracking: {order.tracking_number}',
            type='order',
        )
        return success_response(message='Tracking updated.')


class AdminOrderNoteView(APIView):
    permission_classes = [IsAdminOrStaff]

    def post(self, request, pk):
        try:
            order = Order.objects.get(id=pk, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)
        note = request.data.get('note', '').strip()
        order.admin_notes = (order.admin_notes or '') + f"\n[{timezone.now():%Y-%m-%d %H:%M}] {note}"
        order.save(update_fields=['admin_notes', 'updated_at'])
        return success_response(message='Note added.')


class AdminOrderInvoiceView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request, pk):
        try:
            order = Order.objects.prefetch_related('items').select_related(
                'shipping_address', 'user'
            ).get(id=pk, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        from django.http import HttpResponse
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import A4
            import io

            buf = io.BytesIO()
            p = canvas.Canvas(buf, pagesize=A4)
            p.setTitle(f"Invoice - {order.order_number}")

            p.setFillColorRGB(0.106, 0.263, 0.196)
            p.rect(0, 770, 595, 72, fill=1, stroke=0)
            p.setFillColorRGB(1, 1, 1)
            p.setFont("Helvetica-Bold", 20)
            p.drawString(40, 800, "KhadiCraft by Goldy")
            p.setFont("Helvetica", 10)
            p.drawString(40, 783, "Rampur Maniharan, Saharanpur, India")

            p.setFillColorRGB(0, 0, 0)
            p.setFont("Helvetica-Bold", 14)
            p.drawString(40, 745, f"Invoice: {order.order_number}")
            p.setFont("Helvetica", 10)
            p.drawString(40, 728, f"Customer: {order.user.name} ({order.user.email})")
            p.drawString(40, 713, f"Date: {order.created_at.strftime('%d %b %Y')}")
            p.drawString(40, 698, f"Status: {order.status.title()}")

            y = 665
            p.setFont("Helvetica-Bold", 10)
            p.drawString(40, y, "Item")
            p.drawString(320, y, "Qty")
            p.drawString(380, y, "Price")
            p.drawString(460, y, "Total")
            p.line(40, y - 5, 555, y - 5)

            y -= 20
            p.setFont("Helvetica", 10)
            for item in order.items.all():
                p.drawString(40, y, str(item.product_name or '')[:40])
                p.drawString(320, y, str(item.quantity))
                p.drawString(380, y, f"Rs.{item.price}")
                p.drawString(460, y, f"Rs.{item.total}")
                y -= 18

            y -= 10
            p.line(40, y, 555, y)
            y -= 20
            p.drawString(380, y, "Subtotal:")
            p.drawString(460, y, f"Rs.{order.subtotal}")
            y -= 18
            p.drawString(380, y, "Shipping:")
            p.drawString(460, y, f"Rs.{order.shipping_cost}")
            y -= 18
            p.drawString(380, y, "GST (18%):")
            p.drawString(460, y, f"Rs.{order.tax}")
            y -= 18
            p.setFont("Helvetica-Bold", 11)
            p.drawString(380, y, "Total:")
            p.drawString(460, y, f"Rs.{order.total}")

            p.save()
            buf.seek(0)

            response = HttpResponse(buf, content_type='application/pdf')
            response['Content-Disposition'] = (
                f'attachment; filename="invoice-{order.order_number}.pdf"'
            )
            return response
        except ImportError:
            return error_response('PDF generation requires reportlab.', status=500)


# ── Custom Orders ─────────────────────────────────────────────

class AdminCustomOrderListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        qs = CustomOrder.objects.filter(deleted_at__isnull=True).select_related('user', 'assigned_tailor')
        status = request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        pager = PageNumberPagination(); pager.page_size = 20
        page = pager.paginate_queryset(qs, request)
        return success_response({'custom_orders': CustomOrderSerializer(page, many=True).data})


class AdminCustomOrderDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request, pk):
        try:
            order = CustomOrder.objects.prefetch_related('stages').get(id=pk, deleted_at__isnull=True)
        except CustomOrder.DoesNotExist:
            return error_response('Custom order not found.', status=404)
        return success_response({'custom_order': CustomOrderSerializer(order).data})


class AdminCustomOrderStatusView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            order = CustomOrder.objects.get(id=pk, deleted_at__isnull=True)
        except CustomOrder.DoesNotExist:
            return error_response('Custom order not found.', status=404)
        new_status = request.data.get('status')
        order.status = new_status
        order.save(update_fields=['status', 'updated_at'])
        CustomOrderStage.objects.update_or_create(
            custom_order=order, stage=new_status,
            defaults={'status': 'completed', 'completed_at': timezone.now()}
        )
        Notification.objects.create(
            user=order.user,
            title=f'Custom Order Update',
            message=f'Your custom order {order.custom_order_number} is now: {new_status}.',
            type='custom',
        )
        return success_response({'status': order.status}, 'Status updated.')


class AdminCustomOrderAssignView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            order = CustomOrder.objects.get(id=pk, deleted_at__isnull=True)
        except CustomOrder.DoesNotExist:
            return error_response('Custom order not found.', status=404)
        tailor_id = request.data.get('tailor_id')
        try:
            tailor = User.objects.get(id=tailor_id, role='tailor')
        except User.DoesNotExist:
            return error_response('Tailor not found.', status=404)
        order.assigned_tailor = tailor
        order.save(update_fields=['assigned_tailor', 'updated_at'])
        Notification.objects.create(
            user=tailor,
            title='New Order Assigned',
            message=f'Custom order {order.custom_order_number} has been assigned to you.',
            type='custom',
        )
        return success_response(message='Tailor assigned.')


class AdminCustomOrderPriceView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            order = CustomOrder.objects.get(id=pk, deleted_at__isnull=True)
        except CustomOrder.DoesNotExist:
            return error_response('Custom order not found.', status=404)
        order.final_price = request.data.get('final_price', order.final_price)
        order.estimated_ready_date = request.data.get('estimated_ready_date', order.estimated_ready_date)
        order.save(update_fields=['final_price', 'estimated_ready_date', 'updated_at'])
        return success_response(message='Price set.')


class AdminCustomOrderNoteView(APIView):
    permission_classes = [IsAdminOrStaff]

    def post(self, request, pk):
        try:
            order = CustomOrder.objects.get(id=pk, deleted_at__isnull=True)
        except CustomOrder.DoesNotExist:
            return error_response('Custom order not found.', status=404)
        note = request.data.get('note', '').strip()
        order.admin_notes = (order.admin_notes or '') + f"\n[{timezone.now():%Y-%m-%d %H:%M}] {note}"
        order.save(update_fields=['admin_notes', 'updated_at'])
        return success_response(message='Note added.')


class AdminCustomOrderStagesView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request, pk):
        try:
            order = CustomOrder.objects.get(id=pk, deleted_at__isnull=True)
        except CustomOrder.DoesNotExist:
            return error_response('Custom order not found.', status=404)
        from apps.custom_orders.serializers import CustomOrderStageSerializer
        return success_response({'stages': CustomOrderStageSerializer(order.stages.all(), many=True).data})


# ── Appointments ──────────────────────────────────────────────

class AdminAppointmentListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        qs = Appointment.objects.filter(deleted_at__isnull=True).select_related('user', 'assigned_staff')
        status = request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        pager = PageNumberPagination(); pager.page_size = 20
        page = pager.paginate_queryset(qs, request)
        return success_response({'appointments': AppointmentSerializer(page, many=True).data})


class AdminAppointmentDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request, pk):
        try:
            appt = Appointment.objects.get(id=pk, deleted_at__isnull=True)
        except Appointment.DoesNotExist:
            return error_response('Appointment not found.', status=404)
        return success_response({'appointment': AppointmentSerializer(appt).data})


class AdminAppointmentStatusView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            appt = Appointment.objects.get(id=pk, deleted_at__isnull=True)
        except Appointment.DoesNotExist:
            return error_response('Appointment not found.', status=404)
        appt.status = request.data.get('status', appt.status)
        appt.save(update_fields=['status', 'updated_at'])
        return success_response({'status': appt.status}, 'Status updated.')


class AdminAppointmentAssignView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            appt = Appointment.objects.get(id=pk, deleted_at__isnull=True)
        except Appointment.DoesNotExist:
            return error_response('Appointment not found.', status=404)
        staff_id = request.data.get('staff_id')
        try:
            staff = User.objects.get(id=staff_id, role__in=['staff', 'admin'])
        except User.DoesNotExist:
            return error_response('Staff member not found.', status=404)
        appt.assigned_staff = staff
        appt.save(update_fields=['assigned_staff', 'updated_at'])
        return success_response(message='Staff assigned.')


class AdminAppointmentNoteView(APIView):
    permission_classes = [IsAdminOrStaff]

    def post(self, request, pk):
        try:
            appt = Appointment.objects.get(id=pk, deleted_at__isnull=True)
        except Appointment.DoesNotExist:
            return error_response('Appointment not found.', status=404)
        note = request.data.get('note', '').strip()
        appt.admin_notes = (appt.admin_notes or '') + f"\n[{timezone.now():%Y-%m-%d %H:%M}] {note}"
        appt.save(update_fields=['admin_notes', 'updated_at'])
        return success_response(message='Note added.')


class AdminAppointmentCalendarView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        year = int(request.query_params.get('year', date.today().year))
        month = int(request.query_params.get('month', date.today().month))
        appts = Appointment.objects.filter(
            appointment_date__year=year,
            appointment_date__month=month,
            deleted_at__isnull=True,
        )
        return success_response({'appointments': AppointmentSerializer(appts, many=True).data})


# ── Users ─────────────────────────────────────────────────────

class AdminUserListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        qs = User.objects.filter(deleted_at__isnull=True)
        role = request.query_params.get('role')
        if role:
            qs = qs.filter(role=role)
        search = request.query_params.get('search')
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(email__icontains=search))
        pager = PageNumberPagination(); pager.page_size = 20
        page = pager.paginate_queryset(qs, request)
        return success_response({'users': UserSerializer(page, many=True, context={'request': request}).data})


class AdminUserDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request, pk):
        try:
            user = User.objects.get(id=pk, deleted_at__isnull=True)
        except User.DoesNotExist:
            return error_response('User not found.', status=404)
        return success_response({'user': UserSerializer(user, context={'request': request}).data})

    def put(self, request, pk):
        try:
            user = User.objects.get(id=pk, deleted_at__isnull=True)
        except User.DoesNotExist:
            return error_response('User not found.', status=404)
        for f in ['name', 'phone', 'role', 'is_active_account']:
            if f in request.data:
                setattr(user, f, request.data[f])
        if 'password' in request.data and request.data['password']:
            user.set_password(request.data['password'])
        user.save()
        return success_response({'user': UserSerializer(user, context={'request': request}).data}, 'Updated.')

    def delete(self, request, pk):
        try:
            user = User.objects.get(id=pk, deleted_at__isnull=True)
        except User.DoesNotExist:
            return error_response('User not found.', status=404)
        if Order.objects.filter(user=user, status__in=['pending', 'confirmed', 'processing']).exists():
            return error_response('Cannot delete user with active orders.', status=422)
        user.soft_delete()
        return success_response(message='User deleted.')


class AdminUserToggleView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            user = User.objects.get(id=pk)
        except User.DoesNotExist:
            return error_response('User not found.', status=404)
        user.is_active_account = not user.is_active_account
        user.save(update_fields=['is_active_account'])
        return success_response({'is_active': user.is_active_account}, 'Toggled.')


class AdminUserRoleView(APIView):
    permission_classes = [IsAdmin]

    def put(self, request, pk):
        try:
            user = User.objects.get(id=pk)
        except User.DoesNotExist:
            return error_response('User not found.', status=404)
        role = request.data.get('role')
        if role not in ('customer', 'tailor', 'staff', 'admin'):
            return error_response('Invalid role.', status=422)
        user.role = role
        user.save(update_fields=['role'])
        return success_response({'role': user.role}, 'Role updated.')


class AdminTailorListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        tailors = User.objects.filter(role='tailor', deleted_at__isnull=True)
        return success_response({'tailors': UserSerializer(tailors, many=True, context={'request': request}).data})


class AdminStaffListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        staff = User.objects.filter(role__in=['staff', 'admin'], deleted_at__isnull=True)
        return success_response({'staff': UserSerializer(staff, many=True, context={'request': request}).data})


# ── Inventory ─────────────────────────────────────────────────

class AdminInventoryListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        products = Product.objects.filter(deleted_at__isnull=True).values(
            'id', 'name', 'sku', 'stock', 'low_stock_alert'
        )
        return success_response({'inventory': list(products)})


class AdminInventoryLowStockView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        products = Product.objects.filter(
            stock__lte=5, is_active=True, deleted_at__isnull=True
        ).values('id', 'name', 'sku', 'stock', 'low_stock_alert')
        return success_response({'low_stock': list(products)})


class AdminInventoryAdjustView(APIView):
    permission_classes = [IsAdminOrStaff]

    def post(self, request):
        adjustments = request.data.get('adjustments', [])
        for adj in adjustments:
            try:
                product = Product.objects.get(id=adj['product_id'])
            except Product.DoesNotExist:
                continue
            qty = int(adj.get('quantity', 0))
            adj_type = adj.get('type', 'adjustment')
            stock_before = product.stock
            if adj_type == 'stock_in':
                product.stock += qty
            elif adj_type == 'stock_out':
                product.stock = max(0, product.stock - qty)
            else:
                product.stock += qty
            product.save(update_fields=['stock'])
            InventoryLog.objects.create(
                product=product, type=adj_type, quantity=qty,
                stock_before=stock_before, stock_after=product.stock,
                notes=adj.get('notes', ''), created_by=request.user,
            )
        return success_response(message='Inventory adjusted.')


class AdminInventoryLogsView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        logs = InventoryLog.objects.select_related('product', 'created_by')
        pager = PageNumberPagination(); pager.page_size = 50
        page = pager.paginate_queryset(logs, request)
        data = [{
            'id': l.id, 'product': l.product.name, 'type': l.type,
            'quantity': l.quantity, 'stock_before': l.stock_before,
            'stock_after': l.stock_after, 'notes': l.notes,
            'created_by': l.created_by.name if l.created_by else None,
            'created_at': l.created_at,
        } for l in page]
        return success_response({'logs': data})


class AdminInventoryProductLogsView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request, product_id):
        logs = InventoryLog.objects.filter(product_id=product_id)
        data = [{
            'id': l.id, 'type': l.type, 'quantity': l.quantity,
            'stock_before': l.stock_before, 'stock_after': l.stock_after,
            'notes': l.notes, 'created_at': l.created_at,
        } for l in logs]
        return success_response({'logs': data})


# ── Wholesale ─────────────────────────────────────────────────

class AdminWholesaleBuyersView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        buyers = WholesaleBuyer.objects.all()
        status = request.query_params.get('status')
        if status:
            buyers = buyers.filter(status=status)
        return success_response({'buyers': BuyerSerializer(buyers, many=True).data})


class AdminWholesaleBuyerStatusView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            buyer = WholesaleBuyer.objects.get(id=pk)
        except WholesaleBuyer.DoesNotExist:
            return error_response('Buyer not found.', status=404)
        buyer.status = request.data.get('status', buyer.status)
        if buyer.status == 'approved':
            buyer.approved_at = timezone.now()
        buyer.save()
        return success_response({'status': buyer.status}, 'Status updated.')


class AdminWholesaleBuyerDiscountView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            buyer = WholesaleBuyer.objects.get(id=pk)
        except WholesaleBuyer.DoesNotExist:
            return error_response('Buyer not found.', status=404)
        buyer.discount_percentage = request.data.get('discount_percentage', buyer.discount_percentage)
        buyer.save(update_fields=['discount_percentage'])
        return success_response({'discount_percentage': float(buyer.discount_percentage)}, 'Discount updated.')


class AdminWholesaleQuotesView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        quotes = WholesaleQuote.objects.all()
        return success_response({'quotes': QuoteSerializer(quotes, many=True).data})


class AdminWholesaleQuoteDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            quote = WholesaleQuote.objects.get(id=pk)
        except WholesaleQuote.DoesNotExist:
            return error_response('Quote not found.', status=404)
        for f in ['status', 'total_amount', 'notes', 'valid_until']:
            if f in request.data:
                setattr(quote, f, request.data[f])
        quote.save()
        return success_response({'quote': QuoteSerializer(quote).data}, 'Quote updated.')


# ── Reviews ───────────────────────────────────────────────────

class AdminReviewListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        reviews = Review.objects.select_related('user', 'product')
        return success_response({'reviews': ReviewSerializer(reviews, many=True).data})


class AdminReviewApproveView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            review = Review.objects.get(id=pk)
        except Review.DoesNotExist:
            return error_response('Review not found.', status=404)
        review.is_approved = True
        review.save(update_fields=['is_approved'])
        return success_response(message='Review approved.')


class AdminReviewReplyView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            review = Review.objects.get(id=pk)
        except Review.DoesNotExist:
            return error_response('Review not found.', status=404)
        review.admin_reply = request.data.get('reply', '')
        review.save(update_fields=['admin_reply'])
        return success_response(message='Reply saved.')


class AdminReviewDeleteView(APIView):
    permission_classes = [IsAdminOrStaff]

    def delete(self, request, pk):
        try:
            Review.objects.get(id=pk).delete()
        except Review.DoesNotExist:
            return error_response('Review not found.', status=404)
        return success_response(message='Review deleted.')


# ── Banners ───────────────────────────────────────────────────

class AdminBannerListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        banners = Banner.objects.all()
        return success_response({'banners': BannerSerializer(banners, many=True).data})

    def post(self, request):
        data = {k: request.data[k] for k in [
            'title', 'subtitle', 'link', 'button_text', 'position',
            'is_active', 'sort_order', 'start_date', 'end_date',
        ] if k in request.data}
        if 'image' in request.FILES:
            data['image'] = upload_file(request.FILES['image'], 'banners')
        banner = Banner.objects.create(**data)
        return success_response({'banner': BannerSerializer(banner).data}, 'Created.', 201)


class AdminBannerDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            banner = Banner.objects.get(id=pk)
        except Banner.DoesNotExist:
            return error_response('Banner not found.', status=404)
        for f in ['title', 'subtitle', 'link', 'button_text', 'position', 'is_active', 'sort_order']:
            if f in request.data:
                setattr(banner, f, request.data[f])
        if 'image' in request.FILES:
            banner.image = upload_file(request.FILES['image'], 'banners')
        banner.save()
        return success_response({'banner': BannerSerializer(banner).data}, 'Updated.')

    def delete(self, request, pk):
        try:
            Banner.objects.get(id=pk).delete()
        except Banner.DoesNotExist:
            return error_response('Banner not found.', status=404)
        return success_response(message='Banner deleted.')


class AdminBannerToggleView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            banner = Banner.objects.get(id=pk)
        except Banner.DoesNotExist:
            return error_response('Banner not found.', status=404)
        banner.is_active = not banner.is_active
        banner.save(update_fields=['is_active'])
        return success_response({'is_active': banner.is_active})


# ── Settings ──────────────────────────────────────────────────

class AdminSettingsListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        settings_qs = Setting.objects.all()
        grouped = {}
        for s in settings_qs:
            grouped.setdefault(s.group, {})[s.key] = {'value': s.value, 'type': s.type, 'label': s.label}
        return success_response({'settings': grouped})


class AdminSettingsUpdateView(APIView):
    permission_classes = [IsAdmin]

    def put(self, request):
        for key, value in request.data.items():
            Setting.set(key, value)
        return success_response(message='Settings updated.')


class AdminSettingsUploadView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        file = request.FILES.get('file')
        key = request.data.get('key', 'site.logo')
        if not file:
            return error_response('No file provided.', status=422)
        path = upload_file(file, 'settings')
        Setting.set(key, path)
        return success_response({'path': path, 'key': key}, 'Asset uploaded.')


# ── Fabric Types ──────────────────────────────────────────────

class AdminFabricTypeListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        fts = FabricType.objects.all()
        return success_response({'fabric_types': FabricTypeSerializer(fts, many=True).data})

    def post(self, request):
        ft = FabricType.objects.create(
            name=request.data.get('name', ''),
            description=request.data.get('description', ''),
            care_instructions=request.data.get('care_instructions', ''),
            season=request.data.get('season', ''),
            is_active=request.data.get('is_active', True),
        )
        return success_response({'fabric_type': FabricTypeSerializer(ft).data}, 'Created.', 201)


class AdminFabricTypeDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            ft = FabricType.objects.get(id=pk)
        except FabricType.DoesNotExist:
            return error_response('Fabric type not found.', status=404)
        for f in ['name', 'description', 'care_instructions', 'season', 'is_active']:
            if f in request.data:
                setattr(ft, f, request.data[f])
        ft.save()
        return success_response({'fabric_type': FabricTypeSerializer(ft).data}, 'Updated.')

    def delete(self, request, pk):
        try:
            FabricType.objects.get(id=pk).delete()
        except FabricType.DoesNotExist:
            return error_response('Fabric type not found.', status=404)
        return success_response(message='Deleted.')


# ── Time Slots ────────────────────────────────────────────────

class AdminTimeSlotListView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        from apps.appointments.views import AppointmentSerializer as _
        slots = TimeSlot.objects.all()
        from rest_framework import serializers as s

        class TSer(s.ModelSerializer):
            class Meta:
                model = TimeSlot
                fields = '__all__'

        return success_response({'time_slots': TSer(slots, many=True).data})

    def post(self, request):
        from rest_framework import serializers as s

        class TSer(s.ModelSerializer):
            class Meta:
                model = TimeSlot
                fields = '__all__'

        ser = TSer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)
        slot = ser.save()
        return success_response({'time_slot': TSer(slot).data}, 'Created.', 201)


class AdminTimeSlotDetailView(APIView):
    permission_classes = [IsAdminOrStaff]

    def put(self, request, pk):
        try:
            slot = TimeSlot.objects.get(id=pk)
        except TimeSlot.DoesNotExist:
            return error_response('Time slot not found.', status=404)
        for f in ['slot_label', 'start_time', 'end_time', 'max_bookings', 'is_active', 'days_available']:
            if f in request.data:
                setattr(slot, f, request.data[f])
        slot.save()
        return success_response(message='Updated.')

    def delete(self, request, pk):
        try:
            TimeSlot.objects.get(id=pk).delete()
        except TimeSlot.DoesNotExist:
            return error_response('Time slot not found.', status=404)
        return success_response(message='Deleted.')


# ── Reports ───────────────────────────────────────────────────

class AdminReportSalesView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        period = request.query_params.get('period', 'monthly')
        orders = Order.objects.filter(
            payment_status='paid', deleted_at__isnull=True
        )
        if period == 'daily':
            from django.db.models.functions import TruncDay
            data = orders.annotate(period=TruncDay('created_at')).values('period').annotate(
                total=Sum('total'), count=Count('id')
            ).order_by('period')
        else:
            from django.db.models.functions import TruncMonth
            data = orders.annotate(period=TruncMonth('created_at')).values('period').annotate(
                total=Sum('total'), count=Count('id')
            ).order_by('period')
        return success_response({'sales': list(data)})


class AdminReportOrdersView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        status_counts = {
            s: Order.objects.filter(status=s, deleted_at__isnull=True).count()
            for s, _ in Order.STATUS_CHOICES
        }
        payment_counts = {
            s: Order.objects.filter(payment_status=s, deleted_at__isnull=True).count()
            for s, _ in Order.PAYMENT_STATUS_CHOICES
        }
        return success_response({'by_status': status_counts, 'by_payment': payment_counts})


class AdminReportProductsView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        top_sellers = OrderItem.objects.values(
            'product__name', 'product_id'
        ).annotate(
            total_sold=Sum('quantity'), revenue=Sum('total')
        ).order_by('-total_sold')[:10]
        return success_response({'top_sellers': list(top_sellers)})


class AdminReportCustomersView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        top_spenders = Order.objects.filter(
            payment_status='paid', deleted_at__isnull=True
        ).values('user__name', 'user__email').annotate(
            total_spent=Sum('total'), order_count=Count('id')
        ).order_by('-total_spent')[:10]
        return success_response({'top_spenders': list(top_spenders)})


class AdminReportInventoryView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        movements = InventoryLog.objects.values('type').annotate(
            total_qty=Sum('quantity'), count=Count('id')
        )
        return success_response({'movements': list(movements)})


class AdminReportCustomOrdersView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        from collections import Counter
        orders = CustomOrder.objects.filter(deleted_at__isnull=True)
        status_counts = Counter(o.status for o in orders)
        return success_response({
            'total': orders.count(),
            'by_status': dict(status_counts),
            'style_distribution': dict(Counter(o.style_type for o in orders)),
        })


class AdminReportTailorView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        tailors = User.objects.filter(role='tailor')
        result = []
        for tailor in tailors:
            assigned = CustomOrder.objects.filter(assigned_tailor=tailor, deleted_at__isnull=True)
            result.append({
                'tailor_id': tailor.id,
                'tailor_name': tailor.name,
                'total_assigned': assigned.count(),
                'completed': assigned.filter(status__in=['delivered', 'ready']).count(),
                'in_progress': assigned.filter(
                    status__in=['cutting', 'stitching', 'finishing', 'quality_check']
                ).count(),
            })
        return success_response({'tailor_performance': result})


class AdminReportExportView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request, report_type):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{report_type}-report.csv"'
        writer = csv.writer(response)

        if report_type == 'orders':
            writer.writerow(['Order Number', 'Customer', 'Total', 'Status', 'Date'])
            for o in Order.objects.filter(deleted_at__isnull=True).select_related('user'):
                writer.writerow([o.order_number, o.user.name, o.total, o.status, o.created_at.date()])
        elif report_type == 'products':
            writer.writerow(['Name', 'SKU', 'Stock', 'Price', 'Is Active'])
            for p in Product.objects.filter(deleted_at__isnull=True):
                writer.writerow([p.name, p.sku, p.stock, p.price, p.is_active])
        elif report_type == 'customers':
            writer.writerow(['Name', 'Email', 'Phone', 'Role', 'Joined'])
            for u in User.objects.filter(deleted_at__isnull=True):
                writer.writerow([u.name, u.email, u.phone, u.role, u.created_at.date()])
        else:
            writer.writerow(['No data for this report type.'])

        return response
