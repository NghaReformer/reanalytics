"""
Views for products app
"""

from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import ProductCategory, Product, ProductPrice
from .serializers import (
    ProductCategorySerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    ProductCreateUpdateSerializer,
    ProductPriceSerializer
)
from .filters import ProductFilter, ProductCategoryFilter


class ProductCategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for product categories.

    Endpoints:
    - list: GET /api/v1/product-categories/
    - create: POST /api/v1/product-categories/
    - retrieve: GET /api/v1/product-categories/{id}/
    - update: PUT /api/v1/product-categories/{id}/
    - partial_update: PATCH /api/v1/product-categories/{id}/
    - destroy: DELETE /api/v1/product-categories/{id}/
    """

    queryset = ProductCategory.objects.select_related('parent_category').all()
    serializer_class = ProductCategorySerializer
    filterset_fields = ['parent_category', 'is_active']
    search_fields = ['name', 'slug', 'description']
    ordering_fields = ['sort_order', 'name', 'created_at']
    ordering = ['sort_order', 'name']

    def get_permissions(self):
        """Allow read access to all, write access to admin"""
        if self.action in ['list', 'retrieve']:
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]


class ProductViewSet(viewsets.ModelViewSet):
    """
    ViewSet for product management.

    Endpoints:
    - list: GET /api/v1/products/
    - create: POST /api/v1/products/
    - retrieve: GET /api/v1/products/{id}/
    - update: PUT /api/v1/products/{id}/
    - partial_update: PATCH /api/v1/products/{id}/
    - destroy: DELETE /api/v1/products/{id}/
    - active: GET /api/v1/products/active/
    """

    queryset = Product.objects.select_related('category').prefetch_related('prices').all()
    filterset_class = ProductFilter
    search_fields = ['name', 'slug', 'description']
    ordering_fields = ['name', 'created_at']
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return ProductListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return ProductCreateUpdateSerializer
        return ProductDetailSerializer

    def get_permissions(self):
        """Allow read access to all, write access to admin"""
        if self.action in ['list', 'retrieve', 'active']:
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active products"""
        products = self.get_queryset().filter(status='active')

        # Apply pagination
        page = self.paginate_queryset(products)
        if page is not None:
            serializer = ProductListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ProductListSerializer(products, many=True)
        return Response(serializer.data)


class ProductPriceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for product prices.

    Endpoints:
    - list: GET /api/v1/product-prices/
    - create: POST /api/v1/product-prices/
    - retrieve: GET /api/v1/product-prices/{id}/
    - update: PUT /api/v1/product-prices/{id}/
    - partial_update: PATCH /api/v1/product-prices/{id}/
    - destroy: DELETE /api/v1/product-prices/{id}/
    - current: GET /api/v1/product-prices/current/
    """

    queryset = ProductPrice.objects.select_related('product').all()
    serializer_class = ProductPriceSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_fields = ['product', 'price_type', 'is_current', 'currency']
    ordering_fields = ['effective_from', 'amount']
    ordering = ['-effective_from']

    def get_permissions(self):
        """Allow read access to all, write access to admin"""
        if self.action in ['list', 'retrieve', 'current']:
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]

    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get all current prices"""
        prices = self.get_queryset().filter(is_current=True)
        serializer = self.get_serializer(prices, many=True)
        return Response(serializer.data)
