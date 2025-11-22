"""
Serializers for schools app
"""

from rest_framework import serializers
from .models import School, SchoolFaculty, Specialization


class SpecializationSerializer(serializers.ModelSerializer):
    """Serializer for specializations"""

    faculty_name = serializers.CharField(source='faculty.faculty_name', read_only=True)

    class Meta:
        model = Specialization
        fields = [
            'id', 'faculty', 'faculty_name',
            'specialization_name', 'specialization_code',
            'description', 'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class SchoolFacultySerializer(serializers.ModelSerializer):
    """Serializer for school faculties"""

    school_name = serializers.CharField(source='school.school_name', read_only=True)
    specializations = SpecializationSerializer(many=True, read_only=True)

    class Meta:
        model = SchoolFaculty
        fields = [
            'id', 'school', 'school_name',
            'faculty_name', 'faculty_code',
            'description', 'is_active', 'created_at',
            'specializations'
        ]
        read_only_fields = ['id', 'created_at']


class SchoolFacultyListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing faculties"""

    school_name = serializers.CharField(source='school.school_name', read_only=True)

    class Meta:
        model = SchoolFaculty
        fields = [
            'id', 'school', 'school_name',
            'faculty_name', 'faculty_code', 'is_active'
        ]
        read_only_fields = fields


class SchoolSerializer(serializers.ModelSerializer):
    """Serializer for schools"""

    country_name = serializers.CharField(source='country.name', read_only=True, allow_null=True)
    region_name = serializers.CharField(source='region.name', read_only=True, allow_null=True)
    faculties = SchoolFacultyListSerializer(many=True, read_only=True)

    class Meta:
        model = School
        fields = [
            'id', 'school_name', 'school_code', 'school_type',
            'country', 'country_name', 'region', 'region_name',
            'city', 'address', 'latitude', 'longitude',
            'phone', 'email', 'website',
            'is_active', 'metadata',
            'created_at', 'updated_at',
            'faculties'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SchoolListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing schools"""

    country_name = serializers.CharField(source='country.name', read_only=True, allow_null=True)

    class Meta:
        model = School
        fields = [
            'id', 'school_name', 'school_code', 'school_type',
            'country', 'country_name', 'city',
            'is_active'
        ]
        read_only_fields = fields
