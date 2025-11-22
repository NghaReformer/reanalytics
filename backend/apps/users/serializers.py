"""
Serializers for users app
"""

import re
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Role, UserRole

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'},
        help_text='Password must be at least 8 characters with uppercase, lowercase, number, and special character'
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text='Must match the password field exactly'
    )

    class Meta:
        model = User
        fields = [
            'id', 'email', 'password', 'password_confirm',
            'first_name', 'last_name', 'phone', 'avatar_url',
            'timezone', 'language'
        ]
        extra_kwargs = {
            'first_name': {'required': True},
            'last_name': {'required': True},
        }

    def validate_password(self, value):
        """
        Enforce strong password policy
        SECURITY: Enhanced password requirements
        """
        if len(value) < 8:
            raise serializers.ValidationError(
                "Password must be at least 8 characters long"
            )

        if not re.search(r'[A-Z]', value):
            raise serializers.ValidationError(
                "Password must contain at least one uppercase letter"
            )

        if not re.search(r'[a-z]', value):
            raise serializers.ValidationError(
                "Password must contain at least one lowercase letter"
            )

        if not re.search(r'\d', value):
            raise serializers.ValidationError(
                "Password must contain at least one number"
            )

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', value):
            raise serializers.ValidationError(
                "Password must contain at least one special character (!@#$%^&*(),.?\":{}|<>)"
            )

        # Check for common passwords
        common_passwords = [
            'password', '12345678', 'qwerty', 'admin', 'letmein',
            'welcome', 'monkey', '1234567890', 'password123'
        ]
        if value.lower() in common_passwords:
            raise serializers.ValidationError(
                "This password is too common. Please choose a more secure password."
            )

        return value

    def validate(self, attrs):
        """Validate password match"""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })
        return attrs

    def create(self, validated_data):
        """Create user with hashed password"""
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user data"""

    full_name = serializers.CharField(source='get_full_name', read_only=True)
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'full_name',
            'phone', 'avatar_url', 'timezone', 'language',
            'is_active', 'is_staff', 'is_verified',
            'email_verified_at', 'last_login', 'created_at', 'updated_at',
            'roles'
        ]
        read_only_fields = [
            'id', 'is_active', 'is_staff', 'is_verified',
            'email_verified_at', 'last_login', 'created_at', 'updated_at'
        ]

    def get_roles(self, obj):
        """Get user roles"""
        return [ur.role.slug for ur in obj.user_roles.select_related('role').all()]


class UserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user profile"""

    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'phone', 'avatar_url',
            'timezone', 'language'
        ]


class ChangePasswordSerializer(serializers.Serializer):
    """
    Serializer for password change
    SECURITY: Enforces strong password policy
    """

    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        validators=[validate_password]
    )
    new_password_confirm = serializers.CharField(required=True, write_only=True)

    def validate_new_password(self, value):
        """Enforce strong password policy"""
        if len(value) < 8:
            raise serializers.ValidationError(
                "Password must be at least 8 characters long"
            )

        if not re.search(r'[A-Z]', value):
            raise serializers.ValidationError(
                "Password must contain at least one uppercase letter"
            )

        if not re.search(r'[a-z]', value):
            raise serializers.ValidationError(
                "Password must contain at least one lowercase letter"
            )

        if not re.search(r'\d', value):
            raise serializers.ValidationError(
                "Password must contain at least one number"
            )

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', value):
            raise serializers.ValidationError(
                "Password must contain at least one special character"
            )

        # Check for common passwords
        common_passwords = [
            'password', '12345678', 'qwerty', 'admin', 'letmein',
            'welcome', 'monkey', '1234567890', 'password123'
        ]
        if value.lower() in common_passwords:
            raise serializers.ValidationError(
                "This password is too common"
            )

        return value

    def validate(self, attrs):
        """Validate password match and password history"""
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': 'Passwords do not match.'
            })

        # Prevent reusing the same password
        user = self.context['request'].user
        if user.check_password(attrs['new_password']):
            raise serializers.ValidationError({
                'new_password': 'New password must be different from current password.'
            })

        return attrs

    def validate_old_password(self, value):
        """Validate old password"""
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Old password is incorrect.')
        return value


class RoleSerializer(serializers.ModelSerializer):
    """Serializer for roles"""

    class Meta:
        model = Role
        fields = ['id', 'name', 'slug', 'description', 'permissions', 'created_at']
        read_only_fields = ['id', 'created_at']


class UserRoleSerializer(serializers.ModelSerializer):
    """Serializer for user roles"""

    role_name = serializers.CharField(source='role.name', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    assigned_by_email = serializers.EmailField(source='assigned_by.email', read_only=True)

    class Meta:
        model = UserRole
        fields = [
            'user', 'role', 'role_name', 'user_email',
            'assigned_at', 'assigned_by', 'assigned_by_email'
        ]
        read_only_fields = ['assigned_at', 'assigned_by']


class MinimalUserSerializer(serializers.ModelSerializer):
    """
    Minimal user serializer for authentication responses

    SECURITY: Only includes essential non-sensitive data
    - Excludes PII like phone, timezone, detailed timestamps
    - Returns only what's needed for UI display
    """
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',               # Required for user identification
            'email',            # Required for display (already authenticated)
            'full_name',        # Display name only (combined field)
            'is_staff',         # Required for UI permissions
            'roles'             # Required for authorization checks
        ]
        read_only_fields = ['id', 'email', 'full_name', 'is_staff']

    def get_roles(self, obj):
        """Get user roles (required for authorization)"""
        return [ur.role.slug for ur in obj.user_roles.select_related('role').all()]


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom JWT token serializer with MINIMAL claims

    SECURITY PRINCIPLES:
    1. JWT tokens are stored client-side and can be decoded by anyone
    2. Only include data absolutely necessary for authorization
    3. Never include PII (names, emails) in token payload
    4. Keep token size small for performance

    Token payload contains ONLY:
    - user_id: For identifying user (standard JWT claim)
    - roles: For role-based access control
    - exp/iat: Expiration and issued-at (added by simplejwt)

    Personal data is returned in the response body, not in the token.
    """

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        # SECURITY: Add ONLY non-PII claims needed for authorization
        # DO NOT add email, names, or other personally identifiable information

        # Add roles for authorization (not PII)
        roles = [ur.role.slug for ur in user.user_roles.select_related('role').all()]
        token['roles'] = roles

        # Optional: Add is_staff for admin portal routing (not PII)
        token['is_staff'] = user.is_staff

        return token

    def validate(self, attrs):
        data = super().validate(attrs)

        # SECURITY: Return minimal user data in response (not in token)
        # This data is sent over HTTPS and not stored client-side
        data['user'] = MinimalUserSerializer(self.user).data

        return data
