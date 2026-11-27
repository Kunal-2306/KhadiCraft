from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination

from apps.utils import success_response, error_response, generate_order_number
from apps.products.models import Product, ProductVariant
from apps.profiles.models import Address
from .models import Order, OrderItem
from .serializers import OrderSerializer, OrderCreateSerializer


FREE_SHIPPING_ABOVE = Decimal('999')
SHIPPING_COST = Decimal('50')
GST_RATE = Decimal('0.18')


class OrderListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Order.objects.filter(
            user=request.user, deleted_at__isnull=True
        ).prefetch_related('items')

        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        paginator = PageNumberPagination()
        paginator.page_size = 10
        page = paginator.paginate_queryset(qs, request)
        return success_response({
            'orders': OrderSerializer(page, many=True).data,
            'meta': {
                'total': paginator.page.paginator.count,
                'current_page': paginator.page.number,
                'last_page': paginator.page.paginator.num_pages,
            }
        })

    def post(self, request):
        ser = OrderCreateSerializer(data=request.data)
        if not ser.is_valid():
            return error_response('Validation failed.', ser.errors, 422)

        d = ser.validated_data
        try:
            address = Address.objects.get(id=d['shipping_address_id'], user=request.user)
        except Address.DoesNotExist:
            return error_response('Shipping address not found.', status=404)

        with transaction.atomic():
            subtotal = Decimal('0')
            items_data = []

            for item in d['items']:
                try:
                    product = Product.objects.select_for_update().get(
                        id=item['product_id'], is_active=True, deleted_at__isnull=True
                    )
                except Product.DoesNotExist:
                    return error_response(f"Product {item['product_id']} not found.", status=404)

                variant = None
                if item.get('variant_id'):
                    try:
                        variant = ProductVariant.objects.select_for_update().get(
                            id=item['variant_id'], product=product, is_active=True
                        )
                    except ProductVariant.DoesNotExist:
                        return error_response(f"Variant {item['variant_id']} not found.", status=404)

                # Stock check
                stock_obj = variant if variant else product
                if stock_obj.stock < item['quantity']:
                    return error_response(
                        f"Insufficient stock for {product.name}.", status=422
                    )

                # Deduct stock
                stock_obj.stock -= item['quantity']
                stock_obj.save(update_fields=['stock'])

                price = variant.price if (variant and variant.price) else product.effective_price
                total = price * item['quantity']
                subtotal += total

                items_data.append({
                    'product': product,
                    'variant': variant,
                    'product_name': product.name,
                    'variant_info': f"{variant.size or ''}/{variant.color or ''}".strip('/') if variant else '',
                    'thumbnail': product.thumbnail,
                    'quantity': item['quantity'],
                    'price': price,
                    'total': total,
                })

            shipping_cost = Decimal('0') if subtotal >= FREE_SHIPPING_ABOVE else SHIPPING_COST
            tax = (subtotal + shipping_cost) * GST_RATE
            total = subtotal + shipping_cost + tax

            order = Order.objects.create(
                user=request.user,
                shipping_address=address,
                order_number=generate_order_number(),
                payment_method=d['payment_method'],
                notes=d.get('notes', ''),
                subtotal=subtotal,
                shipping_cost=shipping_cost,
                tax=tax,
                total=total,
            )

            for item in items_data:
                OrderItem.objects.create(order=order, **item)

        return success_response(
            {'order': OrderSerializer(order).data},
            'Order placed successfully.',
            201,
        )


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_number):
        try:
            order = Order.objects.prefetch_related('items').select_related(
                'shipping_address'
            ).get(order_number=order_number, user=request.user, deleted_at__isnull=True)
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)
        return success_response({'order': OrderSerializer(order).data})


class OrderCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            order = Order.objects.prefetch_related('items__product', 'items__variant').get(
                id=pk, user=request.user, deleted_at__isnull=True
            )
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        if order.status not in ('pending', 'confirmed'):
            return error_response('This order cannot be cancelled.', status=422)

        with transaction.atomic():
            for item in order.items.all():
                if item.variant:
                    item.variant.stock += item.quantity
                    item.variant.save(update_fields=['stock'])
                elif item.product:
                    item.product.stock += item.quantity
                    item.product.save(update_fields=['stock'])

            order.status = 'cancelled'
            order.save(update_fields=['status', 'updated_at'])

        return success_response(message='Order cancelled successfully.')


class OrderTrackView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_number):
        try:
            order = Order.objects.get(
                order_number=order_number, user=request.user, deleted_at__isnull=True
            )
        except Order.DoesNotExist:
            return error_response('Order not found.', status=404)

        timeline = {
            'order_number': order.order_number,
            'status': order.status,
            'tracking_number': order.tracking_number,
            'courier': order.courier,
            'estimated_delivery': order.estimated_delivery,
            'delivered_at': order.delivered_at,
            'created_at': order.created_at,
        }
        return success_response({'tracking': timeline})


class OrderInvoiceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            order = Order.objects.prefetch_related('items').select_related(
                'shipping_address', 'user'
            ).get(id=pk, user=request.user, deleted_at__isnull=True)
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

            # Header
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
            p.drawString(40, 728, f"Date: {order.created_at.strftime('%d %b %Y')}")
            p.drawString(40, 713, f"Status: {order.status.title()}")

            # Items
            y = 680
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
