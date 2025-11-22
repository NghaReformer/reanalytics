"""
Serializers for products app
"""

from rest_framework import serializers
from .models import ProductCategory, Product, ProductPrice


class ProductCategorySerializer(serializers.ModelSerializer):
    """Serializer for product categories"""

    parent_category_name = serializers.CharField(source='parent_category.name', read_only=True)
    child_count = serializers.SerializerMethodField()

    class Meta:
        model = ProductCategory
        fields = [
            'id', 'name', 'slug', 'description',
            'parent_category', 'parent_category_name',
            'sort_order', 'is_active', 'child_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_child_count(self, obj):
        """Get number of child categories"""
        return obj.child_categories.count()


class ProductPriceSerializer(serializers.ModelSerializer):
    """Serializer for product prices"""

    class Meta:
        model = ProductPrice
        fields = [
            'id', 'product', 'price_type', 'billing_interval_days',
            'currency', 'amount', 'setup_fee', 'trial_days', 'trial_amount',
            'effective_from', 'effective_to', 'is_current', 'version',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ProductListSerializer(serializers.ModelSerializer):
    """Serializer for product list view (minimal fields)"""

    category_name = serializers.CharField(source='category.name', read_only=True)
    current_price = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'description',
            'product_type', 'status', 'category', 'category_name',
            'thumbnail_url', 'current_price', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_current_price(self, obj):
        """Get current price for product"""
        current_price = obj.prices.filter(is_current=True).first()
        if current_price:
            return {
                'amount': float(current_price.amount),
                'currency': current_price.currency,
                'price_type': current_price.price_type
            }
        return None


class ProductDetailSerializer(serializers.ModelSerializer):
    """Serializer for product detail view (all fields)"""

    category_name = serializers.CharField(source='category.name', read_only=True)
    prices = ProductPriceSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProductCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating products"""

    product_type = serializers.ChoiceField(
        choices=Product.PRODUCT_TYPE_CHOICES,
        required=False,
        default='product',
        help_text='Type of product: course, service, product (default), or certification'
    )

    class Meta:
        model = Product
        fields = [
            'category', 'name', 'slug', 'description', 'long_description',
            'product_type', 'status', 'curriculum', 'duration_days',
            'difficulty_level', 'certification_provider', 'certification_code',
            'exam_duration_minutes', 'thumbnail_url', 'preview_video_url',
            'meta_title', 'meta_description', 'metadata'
        ]
