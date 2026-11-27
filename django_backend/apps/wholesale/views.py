from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import serializers

from apps.utils import success_response, error_response, generate_quote_number
from .models import WholesaleBuyer, WholesaleQuote
from apps.products.models import Product


class BuyerSerializer(serializers.ModelSerializer):
    class Meta:
        model = WholesaleBuyer
        fields = [
            'id', 'business_name', 'gst_number', 'business_type',
            'contact_name', 'phone', 'email',
            'city', 'state', 'pincode',
            'expected_monthly_value', 'discount_percentage',
            'products_interested', 'status', 'approved_at',
        ]


class QuoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = WholesaleQuote
        fields = [
            'id', 'quote_number', 'status', 'total', 'total_amount',
            'items', 'delivery_location', 'delivery_date', 'valid_until',
            'notes', 'created_at',
        ]


class WholesaleApplyView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        required = ['business_name', 'contact_name', 'phone', 'email', 'city', 'state', 'pincode']
        for f in required:
            if not request.data.get(f):
                return error_response(f'{f} is required.', status=422)

        buyer = WholesaleBuyer.objects.create(
            user=request.user if request.user.is_authenticated else None,
            business_name=request.data['business_name'],
            gst_number=request.data.get('gst_number', ''),
            business_type=request.data.get('business_type', ''),
            contact_name=request.data['contact_name'],
            phone=request.data['phone'],
            email=request.data['email'],
            address=request.data.get('address', ''),
            city=request.data['city'],
            state=request.data['state'],
            pincode=request.data['pincode'],
            expected_monthly_value=request.data.get('expected_monthly_value'),
            products_interested=request.data.get('products_interested', []),
            notes=request.data.get('notes', ''),
        )
        return success_response(
            {'buyer': BuyerSerializer(buyer).data},
            'Wholesale application submitted.',
            201,
        )


class WholesaleStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            buyer = WholesaleBuyer.objects.get(user=request.user)
        except WholesaleBuyer.DoesNotExist:
            return success_response({'buyer': None, 'status': 'not_applied'})
        return success_response({'buyer': BuyerSerializer(buyer).data, 'status': buyer.status})


class WholesaleRegisterView(WholesaleApplyView):
    permission_classes = [IsAuthenticated]


class QuoteRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            buyer = WholesaleBuyer.objects.get(user=request.user, status='approved')
        except WholesaleBuyer.DoesNotExist:
            return error_response('You must be an approved wholesale buyer.', status=403)

        items_data = request.data.get('items', [])
        if not items_data:
            return error_response('Items are required.', status=422)

        total = 0
        processed_items = []
        for item in items_data:
            try:
                product = Product.objects.get(id=item['product_id'], is_active=True)
            except (Product.DoesNotExist, KeyError):
                return error_response(f"Product not found.", status=404)

            price = float(product.wholesale_price or product.price) * (
                1 - float(buyer.discount_percentage) / 100
            )
            line_total = price * item.get('quantity', 1)
            total += line_total
            processed_items.append({
                'product_id': product.id,
                'product_name': product.name,
                'quantity': item.get('quantity', 1),
                'unit_price': round(price, 2),
                'total': round(line_total, 2),
            })

        quote = WholesaleQuote.objects.create(
            buyer=buyer,
            user=request.user,
            quote_number=generate_quote_number(),
            items=processed_items,
            total=round(total, 2),
            total_amount=round(total, 2),
            delivery_location=request.data.get('delivery_location', ''),
            delivery_date=request.data.get('delivery_date'),
            valid_until=timezone.now() + timezone.timedelta(days=7),
            notes=request.data.get('notes', ''),
        )
        return success_response(
            {'quote': QuoteSerializer(quote).data},
            'Quote request submitted.',
            201,
        )


class MyQuotesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        quotes = WholesaleQuote.objects.filter(user=request.user)
        return success_response({'quotes': QuoteSerializer(quotes, many=True).data})
