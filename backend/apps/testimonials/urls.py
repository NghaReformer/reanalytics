from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import TestimonialViewSet, TestimonialResponseViewSet

router = DefaultRouter()
router.register(r'testimonials', TestimonialViewSet, basename='testimonial')
router.register(r'responses', TestimonialResponseViewSet, basename='testimonial-response')

urlpatterns = router.urls
