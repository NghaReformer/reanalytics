from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import SchoolViewSet, SchoolFacultyViewSet, SpecializationViewSet

router = DefaultRouter()
router.register(r'schools', SchoolViewSet, basename='school')
router.register(r'faculties', SchoolFacultyViewSet, basename='faculty')
router.register(r'specializations', SpecializationViewSet, basename='specialization')

urlpatterns = router.urls
