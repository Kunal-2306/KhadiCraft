from rest_framework import serializers
from django.conf import settings
from .models import Product, ProductVariant, ProductImage, Category, FabricType


class CategorySerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            'id', 'name', 'slug', 'parent', 'description', 'image',
            'is_active', 'show_in_menu', 'sort_order', 'children',
        ]

    def get_children(self, obj):
        return CategorySerializer(obj.children.filter(is_active=True), many=True).data


class FabricTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = FabricType
        fields = ['id', 'name', 'description', 'care_instructions', 'season', 'is_active']


class ProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = ['id', 'size', 'color', 'color_hex', 'sku', 'stock', 'price', 'is_active']


class ProductImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ['id', 'url', 'alt_text', 'sort_order', 'is_primary']

    def get_url(self, obj):
        request = self.context.get('request')
        url = settings.MEDIA_URL + obj.image_path
        return request.build_absolute_uri(url) if request else url


class ProductListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    fabric_type_name = serializers.CharField(source='fabric_type.name', read_only=True)
    effective_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    average_rating = serializers.FloatField(read_only=True)
    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'sku', 'short_description',
            'price', 'sale_price', 'effective_price',
            'stock', 'product_type', 'unit',
            'is_active', 'is_featured', 'is_custom_available', 'is_wholesale_available',
            'thumbnail_url', 'average_rating', 'views',
            'category', 'category_name', 'fabric_type', 'fabric_type_name',
            'tags', 'created_at',
        ]

    def get_thumbnail_url(self, obj):
        if not obj.thumbnail:
            return None
        request = self.context.get('request')
        url = settings.MEDIA_URL + obj.thumbnail
        return request.build_absolute_uri(url) if request else url


class ProductDetailSerializer(ProductListSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    category = CategorySerializer(read_only=True)
    fabric_type = FabricTypeSerializer(read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    is_out_of_stock = serializers.BooleanField(read_only=True)

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + [
            'description', 'cost_price', 'weight',
            'wholesale_min_qty', 'wholesale_price',
            'is_low_stock', 'is_out_of_stock',
            'meta_title', 'meta_description',
            'low_stock_alert',
            'images', 'variants',
        ]
