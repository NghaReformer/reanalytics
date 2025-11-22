"""
Views for customers app
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction as db_transaction
from django.db.models import Q, Count, Sum
from .models import Customer, CustomerLocation, CustomerSatisfaction
from .serializers import (
    CustomerListSerializer,
    CustomerDetailSerializer,
    CustomerCreateSerializer,
    CustomerUpdateSerializer,
    CustomerLocationSerializer,
    CustomerSatisfactionSerializer,
    CustomerAgentApplicationSerializer,
    CustomerAgentConversionSerializer
)
from .permissions import IsOwnerOrAdmin, IsAgentOrAdmin, CanManageAgentApplications
from .filters import CustomerFilter, CustomerLocationFilter, CustomerSatisfactionFilter


class CustomerViewSet(viewsets.ModelViewSet):
    """
    ViewSet for customer management.

    Endpoints:
    - list: GET /api/v1/customers/
    - create: POST /api/v1/customers/
    - retrieve: GET /api/v1/customers/{id}/
    - update: PUT /api/v1/customers/{id}/
    - partial_update: PATCH /api/v1/customers/{id}/
    - destroy: DELETE /api/v1/customers/{id}/
    - by_agent: GET /api/v1/customers/by-agent/
    - apply_to_become_agent: POST /api/v1/customers/{id}/apply-to-become-agent/
    - approve_agent_application: POST /api/v1/customers/{id}/approve-agent-application/
    - reject_agent_application: POST /api/v1/customers/{id}/reject-agent-application/
    - convert_to_agent: POST /api/v1/customers/{id}/convert-to-agent/
    """

    queryset = Customer.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = CustomerFilter
    search_fields = [
        'customer_number', 'first_name', 'last_name',
        'email', 'phone', 'student_id', 'imel_code'
    ]
    ordering_fields = [
        'created_at', 'updated_at', 'last_purchase_at', 'total_lifetime_value',
        'outstanding_balance', 'customer_number', 'first_name', 'last_name',
        'enrollment_year', 'graduation_year'
    ]
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return CustomerListSerializer
        elif self.action == 'create':
            return CustomerCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return CustomerUpdateSerializer
        return CustomerDetailSerializer

    def get_queryset(self):
        """
        Optimize queryset with select_related and prefetch_related
        PERFORMANCE: Prevents N+1 queries by preloading related objects
        """
        queryset = Customer.objects.select_related(
            'user', 'referred_by_agent', 'referred_by_agent__user',
            'parent_agent', 'parent_agent__user',
            'school', 'faculty', 'specialization',
            'country', 'region_1', 'region_2',
            'converted_to_agent', 'converted_to_agent__user'
        ).prefetch_related(
            'locations',
            'satisfaction_records',
            'transactions'
        )

        # If user is an agent, filter to their customers
        if hasattr(self.request.user, 'agent_profile') and not self.request.user.is_staff:
            agent = self.request.user.agent_profile
            queryset = queryset.filter(
                Q(referred_by_agent=agent) | Q(parent_agent=agent)
            )

        return queryset

    @action(detail=False, methods=['get'])
    def by_agent(self, request):
        """Get customers referred by the authenticated agent"""
        if not hasattr(request.user, 'agent_profile'):
            return Response(
                {'detail': 'You are not registered as an agent.'},
                status=status.HTTP_403_FORBIDDEN
            )

        agent = request.user.agent_profile
        customers = self.get_queryset().filter(referred_by_agent=agent)

        # Apply pagination
        page = self.paginate_queryset(customers)
        if page is not None:
            serializer = CustomerListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = CustomerListSerializer(customers, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def apply_to_become_agent(self, request, pk=None):
        """Customer applies to become an agent"""
        customer = self.get_object()

        # Verify the customer belongs to the authenticated user
        if customer.user != request.user and not request.user.is_staff:
            return Response(
                {'detail': 'You can only apply for your own customer account.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = CustomerAgentApplicationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        success, message = customer.apply_to_become_agent(
            notes=serializer.validated_data.get('notes', '')
        )

        if success:
            return Response(
                {
                    'detail': message,
                    'customer': CustomerDetailSerializer(customer).data
                },
                status=status.HTTP_200_OK
            )
        return Response(
            {'detail': message},
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[permissions.IsAuthenticated, CanManageAgentApplications]
    )
    def approve_agent_application(self, request, pk=None):
        """Approve customer's agent application (admin only)"""
        customer = self.get_object()

        success, message = customer.approve_agent_application(
            approved_by=request.user
        )

        if success:
            return Response(
                {
                    'detail': message,
                    'customer': CustomerDetailSerializer(customer).data
                },
                status=status.HTTP_200_OK
            )
        return Response(
            {'detail': message},
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[permissions.IsAuthenticated, CanManageAgentApplications]
    )
    def reject_agent_application(self, request, pk=None):
        """Reject customer's agent application (admin only)"""
        customer = self.get_object()
        reason = request.data.get('reason', '')

        success, message = customer.reject_agent_application(reason=reason)

        if success:
            return Response(
                {
                    'detail': message,
                    'customer': CustomerDetailSerializer(customer).data
                },
                status=status.HTTP_200_OK
            )
        return Response(
            {'detail': message},
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[permissions.IsAuthenticated, CanManageAgentApplications]
    )
    @db_transaction.atomic
    def convert_to_agent(self, request, pk=None):
        """Convert customer to agent (admin only)"""
        customer = self.get_object()

        serializer = CustomerAgentConversionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        success, message, agent = customer.convert_to_agent(
            agent_code=serializer.validated_data.get('agent_code'),
            approved_by=request.user
        )

        if success:
            from apps.agents.serializers import AgentDetailSerializer
            return Response(
                {
                    'detail': message,
                    'customer': CustomerDetailSerializer(customer).data,
                    'agent': AgentDetailSerializer(agent).data
                },
                status=status.HTTP_201_CREATED
            )
        return Response(
            {'detail': message},
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get customer statistics"""
        queryset = self.get_queryset()

        stats = {
            'total_customers': queryset.count(),
            'active_customers': queryset.filter(is_active=True).count(),
            'inactive_customers': queryset.filter(is_active=False).count(),
            'by_type': dict(
                queryset.values('customer_type').annotate(count=Count('id')).values_list('customer_type', 'count')
            ),
            'by_payment_status': dict(
                queryset.values('payment_status').annotate(count=Count('id')).values_list('payment_status', 'count')
            ),
            'total_lifetime_value': queryset.aggregate(total=Sum('total_lifetime_value'))['total'] or 0,
            'total_outstanding': queryset.aggregate(total=Sum('outstanding_balance'))['total'] or 0,
            'agent_applications': {
                'pending': queryset.filter(agent_application_status='pending').count(),
                'under_review': queryset.filter(agent_application_status='under_review').count(),
                'approved': queryset.filter(agent_application_status='approved').count(),
                'rejected': queryset.filter(agent_application_status='rejected').count(),
                'converted': queryset.filter(agent_application_status='converted').count(),
            }
        }

        return Response(stats)


class CustomerLocationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for customer locations.

    Endpoints:
    - list: GET /api/v1/customer-locations/
    - create: POST /api/v1/customer-locations/
    - retrieve: GET /api/v1/customer-locations/{id}/
    - update: PUT /api/v1/customer-locations/{id}/
    - partial_update: PATCH /api/v1/customer-locations/{id}/
    - destroy: DELETE /api/v1/customer-locations/{id}/
    """

    queryset = CustomerLocation.objects.select_related('customer').all()
    serializer_class = CustomerLocationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = CustomerLocationFilter
    search_fields = ['country_code', 'country_name', 'city', 'postal_code']
    ordering_fields = ['created_at', 'updated_at', 'is_primary', 'detected_at']
    ordering = ['-is_primary', '-created_at']


class CustomerSatisfactionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for customer satisfaction records.

    Endpoints:
    - list: GET /api/v1/customer-satisfaction/
    - create: POST /api/v1/customer-satisfaction/
    - retrieve: GET /api/v1/customer-satisfaction/{id}/
    - update: PUT /api/v1/customer-satisfaction/{id}/
    - partial_update: PATCH /api/v1/customer-satisfaction/{id}/
    - destroy: DELETE /api/v1/customer-satisfaction/{id}/
    - respond: POST /api/v1/customer-satisfaction/{id}/respond/
    """

    queryset = CustomerSatisfaction.objects.select_related(
        'customer', 'transaction', 'responded_by'
    ).all()
    serializer_class = CustomerSatisfactionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = CustomerSatisfactionFilter
    search_fields = ['feedback_text', 'feedback_category', 'response_text']
    ordering_fields = [
        'created_at', 'satisfaction_level', 'service_quality',
        'value_for_money', 'responded_at'
    ]
    ordering = ['-created_at']

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def respond(self, request, pk=None):
        """Respond to customer satisfaction feedback (admin only)"""
        satisfaction = self.get_object()
        response_text = request.data.get('response_text')

        if not response_text:
            return Response(
                {'detail': 'response_text is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from django.utils import timezone
        satisfaction.response_text = response_text
        satisfaction.responded_by = request.user
        satisfaction.responded_at = timezone.now()
        satisfaction.status = 'acknowledged'
        satisfaction.save()

        return Response(
            CustomerSatisfactionSerializer(satisfaction).data,
            status=status.HTTP_200_OK
        )
