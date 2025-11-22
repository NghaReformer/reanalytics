"""
Views for schools app
"""

from rest_framework import viewsets, permissions
from .models import School, SchoolFaculty, Specialization
from .serializers import (
    SchoolSerializer,
    SchoolListSerializer,
    SchoolFacultySerializer,
    SchoolFacultyListSerializer,
    SpecializationSerializer
)


class SchoolViewSet(viewsets.ModelViewSet):
    """
    ViewSet for school management.

    Endpoints:
    - list: GET /api/v1/schools/schools/
    - create: POST /api/v1/schools/schools/
    - retrieve: GET /api/v1/schools/schools/{id}/
    - update: PATCH /api/v1/schools/schools/{id}/
    - destroy: DELETE /api/v1/schools/schools/{id}/
    """

    queryset = School.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ['school_name', 'school_code', 'city', 'email']
    filterset_fields = ['school_type', 'country', 'region', 'is_active']
    ordering_fields = ['school_name', 'school_code', 'created_at']
    ordering = ['school_name']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return SchoolListSerializer
        return SchoolSerializer

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated()]
        else:
            return [permissions.IsAdminUser()]

    def get_queryset(self):
        """Optimize queryset"""
        queryset = School.objects.select_related('country', 'region')

        if self.action == 'retrieve':
            queryset = queryset.prefetch_related('faculties__specializations')

        return queryset


class SchoolFacultyViewSet(viewsets.ModelViewSet):
    """
    ViewSet for school faculty management.

    Endpoints:
    - list: GET /api/v1/schools/faculties/
    - create: POST /api/v1/schools/faculties/
    - retrieve: GET /api/v1/schools/faculties/{id}/
    - update: PATCH /api/v1/schools/faculties/{id}/
    - destroy: DELETE /api/v1/schools/faculties/{id}/
    """

    queryset = SchoolFaculty.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ['faculty_name', 'faculty_code', 'school__school_name']
    filterset_fields = ['school', 'is_active']
    ordering_fields = ['faculty_name', 'created_at']
    ordering = ['faculty_name']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return SchoolFacultyListSerializer
        return SchoolFacultySerializer

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated()]
        else:
            return [permissions.IsAdminUser()]

    def get_queryset(self):
        """Optimize queryset"""
        queryset = SchoolFaculty.objects.select_related('school')

        if self.action == 'retrieve':
            queryset = queryset.prefetch_related('specializations')

        return queryset


class SpecializationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for specialization management.

    Endpoints:
    - list: GET /api/v1/schools/specializations/
    - create: POST /api/v1/schools/specializations/
    - retrieve: GET /api/v1/schools/specializations/{id}/
    - update: PATCH /api/v1/schools/specializations/{id}/
    - destroy: DELETE /api/v1/schools/specializations/{id}/
    """

    queryset = Specialization.objects.all()
    serializer_class = SpecializationSerializer
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ['specialization_name', 'specialization_code', 'faculty__faculty_name']
    filterset_fields = ['faculty', 'is_active']
    ordering_fields = ['specialization_name', 'created_at']
    ordering = ['specialization_name']

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated()]
        else:
            return [permissions.IsAdminUser()]

    def get_queryset(self):
        """Optimize queryset"""
        return Specialization.objects.select_related('faculty__school')
