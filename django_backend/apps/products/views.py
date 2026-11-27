from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q
from django.utils import timezone

from apps.utils import success_response, error_response
from .models import Product, Category, FabricType
from .serializers import (
    ProductListSerializer, ProductDetailSerializer,
    CategorySerializer, FabricTypeSerializer,
)


class ProductListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        qs = Product.objects.filter(is_active=True, deleted_at__isnull=True).select_related(
            'category', 'fabric_type'
        )

        # Filters
        search = request.query_params.get('search')
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(sku__icontains=search))

        category = request.query_params.get('category')
        if category:
            qs = qs.filter(category__slug=category)

        fabric_type = request.query_params.get('fabric_type')
        if fabric_type:
            qs = qs.filter(fabric_type_id=fabric_type)

        min_price = request.query_params.get('min_price')
        if min_price:
            qs = qs.filter(price__gte=min_price)

        max_price = request.query_params.get('max_price')
        if max_price:
            qs = qs.filter(price__lte=max_price)

        in_stock = request.query_params.get('in_stock')
        if in_stock == '1':
            qs = qs.filter(stock__gt=0)

        featured = request.query_params.get('featured')
        if featured == '1':
            qs = qs.filter(is_featured=True)

        sort = request.query_params.get('sort', 'default')
        if sort == 'price_asc':
            qs = qs.order_by('price')
        elif sort == 'price_desc':
            qs = qs.order_by('-price')
        elif sort == 'popular':
            qs = qs.order_by('-views')
        else:
            qs = qs.order_by('-created_at')

        limit = request.query_params.get('limit')
        if limit:
            try:
                qs = qs[:int(limit)]
                serializer = ProductListSerializer(qs, many=True, context={'request': request})
                return success_response({'products': serializer.data})
            except ValueError:
                pass

        per_page = min(int(request.query_params.get('per_page', 15)), 100)
        paginator = PageNumberPagination()
        paginator.page_size = per_page
        page = paginator.paginate_queryset(qs, request)
        serializer = ProductListSerializer(page, many=True, context={'request': request})
        return success_response({
            'products': serializer.data,
            'meta': {
                'total': paginator.page.paginator.count,
                'per_page': per_page,
                'current_page': paginator.page.number,
                'last_page': paginator.page.paginator.num_pages,
            }
        })


class ProductDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        try:
            product = Product.objects.select_related(
                'category', 'fabric_type'
            ).prefetch_related('images', 'variants').get(
                slug=slug, is_active=True, deleted_at__isnull=True
            )
        except Product.DoesNotExist:
            return error_response('Product not found.', status=404)

        product.views += 1
        product.save(update_fields=['views'])

        related = Product.objects.filter(
            category=product.category, is_active=True, deleted_at__isnull=True
        ).exclude(id=product.id)[:6]

        return success_response({
            'product': ProductDetailSerializer(product, context={'request': request}).data,
            'related_products': ProductListSerializer(related, many=True, context={'request': request}).data,
        })


class CategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        cats = Category.objects.filter(
            is_active=True, parent__isnull=True, deleted_at__isnull=True
        ).prefetch_related('children')
        return success_response({'categories': CategorySerializer(cats, many=True).data})


class CategoryProductsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        try:
            cat = Category.objects.get(slug=slug, is_active=True)
        except Category.DoesNotExist:
            return error_response('Category not found.', status=404)

        qs = Product.objects.filter(
            category=cat, is_active=True, deleted_at__isnull=True
        )
        serializer = ProductListSerializer(qs, many=True, context={'request': request})
        return success_response({
            'category': CategorySerializer(cat).data,
            'products': serializer.data,
        })


class FabricTypeListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        fts = FabricType.objects.filter(is_active=True)
        return success_response({'fabric_types': FabricTypeSerializer(fts, many=True).data})
