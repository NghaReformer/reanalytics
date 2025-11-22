"""
Views for users app
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.db.models import Q
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from apps.core.throttling import LoginRateThrottle, RegistrationRateThrottle

from .models import Role, UserRole
from .filters import UserFilter, RoleFilter
from .serializers import (
    UserSerializer,
    UserRegistrationSerializer,
    UserUpdateSerializer,
    ChangePasswordSerializer,
    RoleSerializer,
    UserRoleSerializer,
    CustomTokenObtainPairSerializer
)
from apps.core.api_docs import (
    document_list_endpoint,
    document_retrieve_endpoint,
    document_create_endpoint,
    document_update_endpoint,
    document_delete_endpoint,
    document_custom_action,
    ERROR_RESPONSES,
    SEARCH_PARAMETER,
    ORDERING_PARAMETER,
)

User = get_user_model()


@extend_schema(
    summary='User login',
    description='''
    Authenticate user and obtain JWT access and refresh tokens.

    **Rate Limits:**
    - 5 attempts per minute per IP address
    - After 10 failed attempts within 1 hour, IP will be blocked for 24 hours

    **Response includes:**
    - `access`: JWT access token (valid for 60 minutes)
    - `refresh`: JWT refresh token (valid for 7 days)
    - `user`: Complete user profile object

    **Next Steps:**
    1. Store tokens securely (e.g., httpOnly cookies or secure storage)
    2. Include access token in Authorization header: `Bearer <access_token>`
    3. Refresh token before expiration using /api/v1/auth/refresh/
    ''',
    tags=['Authentication'],
    request=CustomTokenObtainPairSerializer,
    responses={
        200: OpenApiExample(
            'Successful Login',
            value={
                'access': 'eyJ0eXAiOiJKV1QiLCJhbGci...',
                'refresh': 'eyJ0eXAiOiJKV1QiLCJhbGci...',
                'user': {
                    'id': '123e4567-e89b-12d3-a456-426614174000',
                    'email': 'user@example.com',
                    'first_name': 'John',
                    'last_name': 'Doe',
                    'full_name': 'John Doe',
                    'phone': '+1234567890',
                    'is_active': True,
                    'roles': ['agent', 'customer']
                }
            }
        ),
        401: ERROR_RESPONSES[401],
        429: OpenApiExample(
            'Rate Limit Exceeded',
            value={'detail': 'Too many login attempts. Please try again later.'}
        ),
    }
)
class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom JWT token view with user data
    SECURITY: Rate limited to prevent brute force attacks
    - 5 attempts per minute per IP
    - IP blocking after 10 failed attempts
    """
    serializer_class = CustomTokenObtainPairSerializer
    throttle_classes = [LoginRateThrottle]


@extend_schema_view(
    list=extend_schema(
        summary='List all users',
        description='Retrieve a paginated list of users. **Admin only.**',
        tags=['Users'],
        parameters=[
            SEARCH_PARAMETER,
            ORDERING_PARAMETER,
            OpenApiParameter('is_active', type=bool, description='Filter by active status'),
            OpenApiParameter('is_staff', type=bool, description='Filter by staff status'),
            OpenApiParameter('is_verified', type=bool, description='Filter by verified status'),
        ],
        responses={200: UserSerializer(many=True), **ERROR_RESPONSES}
    ),
    create=extend_schema(
        summary='Register new user',
        description='''
        Create a new user account (registration).

        **Public endpoint** - No authentication required.

        **Password Requirements:**
        - Minimum 8 characters
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one number
        - At least one special character (!@#$%^&*(),.?":{}|<>)
        - Cannot be a common password

        **Rate Limits:**
        - 5 registrations per minute per IP
        ''',
        tags=['Authentication'],
        request=UserRegistrationSerializer,
        responses={
            201: UserSerializer,
            **ERROR_RESPONSES
        },
        examples=[
            OpenApiExample(
                'Registration Request',
                value={
                    'email': 'newuser@example.com',
                    'password': 'SecurePass123!',
                    'password_confirm': 'SecurePass123!',
                    'first_name': 'John',
                    'last_name': 'Doe',
                    'phone': '+1234567890',
                    'timezone': 'America/New_York',
                    'language': 'en'
                },
                request_only=True,
            ),
        ]
    ),
    retrieve=extend_schema(
        summary='Get user details',
        description='Retrieve detailed information about a specific user.',
        tags=['Users'],
        responses={200: UserSerializer, **ERROR_RESPONSES}
    ),
    update=extend_schema(
        summary='Update user (full)',
        description='Update all fields of a user profile.',
        tags=['Users'],
        request=UserUpdateSerializer,
        responses={200: UserSerializer, **ERROR_RESPONSES}
    ),
    partial_update=extend_schema(
        summary='Update user (partial)',
        description='Update specific fields of a user profile.',
        tags=['Users'],
        request=UserUpdateSerializer,
        responses={200: UserSerializer, **ERROR_RESPONSES}
    ),
    destroy=extend_schema(
        summary='Delete user',
        description='Permanently delete a user account. **Admin only.**',
        tags=['Users'],
        responses={204: None, **ERROR_RESPONSES}
    ),
)
class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for user management.
    SECURITY: Rate limited registration to prevent abuse
    - 5 registrations per minute per IP

    Endpoints:
    - list: GET /api/v1/auth/users/
    - create: POST /api/v1/auth/users/ (registration)
    - retrieve: GET /api/v1/auth/users/{id}/
    - update: PUT /api/v1/auth/users/{id}/
    - partial_update: PATCH /api/v1/auth/users/{id}/
    - destroy: DELETE /api/v1/auth/users/{id}/
    - me: GET /api/v1/auth/users/me/
    - change_password: POST /api/v1/auth/users/change-password/
    - logout: POST /api/v1/auth/users/logout/
    """

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = UserFilter
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering_fields = ['created_at', 'email', 'first_name', 'last_name']
    ordering = ['-created_at']

    def get_throttles(self):
        """Apply different throttles based on action"""
        if self.action == 'create':
            # Registration gets special throttle
            return [RegistrationRateThrottle()]
        return super().get_throttles()

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'create':
            return UserRegistrationSerializer
        elif self.action in ['update', 'partial_update']:
            return UserUpdateSerializer
        return UserSerializer

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action == 'create':
            # Allow anyone to register
            return [permissions.AllowAny()]
        elif self.action in ['list', 'destroy']:
            # Only admin can list all users or delete
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        """Optimize queryset with select_related"""
        return User.objects.select_related().prefetch_related('user_roles__role')

    @extend_schema(
        summary='Get current user',
        description='Retrieve the profile of the currently authenticated user.',
        tags=['Users'],
        responses={200: UserSerializer, **ERROR_RESPONSES}
    )
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Get current user profile"""
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)

    @extend_schema(
        summary='Change password',
        description='''
        Change the current user's password.

        **Requirements:**
        - Must provide correct old password
        - New password must meet security requirements
        - New password must be different from current password

        ''',
        tags=['Authentication'],
        request=ChangePasswordSerializer,
        responses={
            200: OpenApiExample(
                'Success',
                value={'detail': 'Password updated successfully.'}
            ),
            **ERROR_RESPONSES
        },
        examples=[
            OpenApiExample(
                'Password Change Request',
                value={
                    'old_password': 'OldPassword123!',
                    'new_password': 'NewSecurePass456!',
                    'new_password_confirm': 'NewSecurePass456!'
                },
                request_only=True,
            ),
        ]
    )
    @action(detail=False, methods=['post'])
    def change_password(self, request):
        """
        Change user password
        Uses default user rate throttle (1000/hour)
        """
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            # Set new password
            request.user.set_password(serializer.validated_data['new_password'])
            request.user.save()
            return Response({
                'detail': 'Password updated successfully.'
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary='Logout user',
        description='''
        Logout the current user by blacklisting their refresh token.

        **Request Body:**
        - `refresh`: The refresh token to blacklist

        After logout, the refresh token cannot be used to obtain new access tokens.
        The current access token remains valid until it expires.
        ''',
        tags=['Authentication'],
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'refresh': {'type': 'string', 'description': 'Refresh token to blacklist'}
                },
                'required': ['refresh']
            }
        },
        responses={
            200: OpenApiExample(
                'Success',
                value={'detail': 'Successfully logged out.'}
            ),
            400: OpenApiExample(
                'Invalid Token',
                value={'detail': 'Invalid token or token already blacklisted.'}
            ),
        },
        examples=[
            OpenApiExample(
                'Logout Request',
                value={'refresh': 'eyJ0eXAiOiJKV1QiLCJhbGci...'},
                request_only=True,
            ),
        ]
    )
    @action(detail=False, methods=['post'])
    def logout(self, request):
        """Logout user by blacklisting refresh token"""
        try:
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            return Response({
                'detail': 'Successfully logged out.'
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'detail': 'Invalid token or token already blacklisted.'
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def assign_role(self, request, pk=None):
        """Assign role to user (admin only)"""
        user = self.get_object()
        role_id = request.data.get('role_id')

        if not role_id:
            return Response(
                {'detail': 'role_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            role = Role.objects.get(id=role_id)
        except Role.DoesNotExist:
            return Response(
                {'detail': 'Role not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Create or get user role
        user_role, created = UserRole.objects.get_or_create(
            user=user,
            role=role,
            defaults={'assigned_by': request.user}
        )

        if not created:
            return Response(
                {'detail': 'User already has this role.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            UserRoleSerializer(user_role).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def remove_role(self, request, pk=None):
        """Remove role from user (admin only)"""
        user = self.get_object()
        role_id = request.data.get('role_id')

        if not role_id:
            return Response(
                {'detail': 'role_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user_role = UserRole.objects.get(user=user, role_id=role_id)
            user_role.delete()
            return Response(
                {'detail': 'Role removed successfully.'},
                status=status.HTTP_200_OK
            )
        except UserRole.DoesNotExist:
            return Response(
                {'detail': 'User does not have this role.'},
                status=status.HTTP_404_NOT_FOUND
            )


class RoleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for role management.

    Endpoints:
    - list: GET /api/v1/auth/roles/
    - create: POST /api/v1/auth/roles/
    - retrieve: GET /api/v1/auth/roles/{id}/
    - update: PUT /api/v1/auth/roles/{id}/
    - partial_update: PATCH /api/v1/auth/roles/{id}/
    - destroy: DELETE /api/v1/auth/roles/{id}/
    """

    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [permissions.IsAdminUser]
    search_fields = ['name', 'slug']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']

    def get_permissions(self):
        """Allow anyone to list/retrieve roles, but only admin to modify"""
        if self.action in ['list', 'retrieve']:
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]


class UserRoleViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only ViewSet for user-role relationships.

    Endpoints:
    - list: GET /api/v1/auth/user-roles/
    - retrieve: GET /api/v1/auth/user-roles/{id}/
    """

    queryset = UserRole.objects.select_related('user', 'role', 'assigned_by').all()
    serializer_class = UserRoleSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_fields = ['user', 'role']
    ordering_fields = ['assigned_at']
    ordering = ['-assigned_at']
