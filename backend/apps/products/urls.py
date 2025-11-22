"""
URL configuration for products app
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProductCategoryViewSet, ProductViewSet, ProductPriceViewSet

router = DefaultRouter()
router.register(r'product-categories', ProductCategoryViewSet, basename='product-category')
router.register(r'products', ProductViewSet, basename='product')
router.register(r'product-prices', ProductPriceViewSet, basename='product-price')

urlpatterns = router.urls
