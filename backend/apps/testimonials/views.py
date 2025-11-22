"""
Views for testimonials app
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Avg, Count
from .models import Testimonial, TestimonialResponse
from .serializers import (
    TestimonialSerializer,
    TestimonialListSerializer,
    TestimonialPublicSerializer,
    TestimonialResponseSerializer
)


class TestimonialViewSet(viewsets.ModelViewSet):
    """
    ViewSet for testimonial management.

    Endpoints:
    - list: GET /api/v1/testimonials/testimonials/
    - create: POST /api/v1/testimonials/testimonials/
    - retrieve: GET /api/v1/testimonials/testimonials/{id}/
    - update: PATCH /api/v1/testimonials/testimonials/{id}/
    - destroy: DELETE /api/v1/testimonials/testimonials/{id}/
    - approve: POST /api/v1/testimonials/testimonials/{id}/approve/
    - reject: POST /api/v1/testimonials/testimonials/{id}/reject/
    - publish: POST /api/v1/testimonials/testimonials/{id}/publish/
    - unpublish: POST /api/v1/testimonials/testimonials/{id}/unpublish/
    - featured: GET /api/v1/testimonials/testimonials/featured/
    - public: GET /api/v1/testimonials/testimonials/public/
    - stats: GET /api/v1/testimonials/testimonials/stats/
    """

    queryset = Testimonial.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    search_fields = [
        'testimonial_number',
        'customer__first_name',
        'customer__last_name',
        'customer__email',
        'title',
        'content',
        'tags'
    ]
    filterset_fields = [
        'customer',
        'product',
        'status',
        'rating',
        'is_featured',
        'display_on_website',
        'testimonial_type',
        'is_verified'
    ]
    ordering_fields = [
        'created_at',
        'published_at',
        'rating',
        'views_count',
        'likes_count',
        'display_order'
    ]
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return TestimonialListSerializer
        elif self.action in ['featured', 'public']:
            return TestimonialPublicSerializer
        return TestimonialSerializer

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'featured', 'public', 'stats']:
            return [permissions.IsAuthenticated()]
        elif self.action in ['create', 'update', 'partial_update']:
            return [permissions.IsAdminUser()]
        elif self.action in ['approve', 'reject', 'publish', 'unpublish', 'destroy']:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        """Optimize queryset"""
        queryset = Testimonial.objects.select_related(
            'customer', 'user', 'product', 'transaction',
            'reviewed_by', 'published_by', 'verified_by',
            'created_by', 'updated_by'
        ).prefetch_related('response')

        return queryset

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def approve(self, request, pk=None):
        """Approve a testimonial (admin only)"""
        testimonial = self.get_object()

        if testimonial.status not in ['pending', 'rejected']:
            return Response(
                {'detail': 'Only pending or rejected testimonials can be approved.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        testimonial.approve(request.user)

        return Response(
            {
                'detail': 'Testimonial approved.',
                'testimonial': TestimonialSerializer(testimonial).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def reject(self, request, pk=None):
        """Reject a testimonial (admin only)"""
        testimonial = self.get_object()

        if testimonial.status != 'pending':
            return Response(
                {'detail': 'Only pending testimonials can be rejected.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        reason = request.data.get('reason', '')
        testimonial.reject(request.user, reason)

        return Response(
            {
                'detail': 'Testimonial rejected.',
                'testimonial': TestimonialSerializer(testimonial).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def publish(self, request, pk=None):
        """Publish a testimonial to website (admin only)"""
        testimonial = self.get_object()

        testimonial.publish(request.user)

        return Response(
            {
                'detail': 'Testimonial published.',
                'testimonial': TestimonialSerializer(testimonial).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def unpublish(self, request, pk=None):
        """Remove testimonial from website (admin only)"""
        testimonial = self.get_object()

        testimonial.unpublish()

        return Response(
            {
                'detail': 'Testimonial unpublished.',
                'testimonial': TestimonialSerializer(testimonial).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured testimonials"""
        testimonials = self.get_queryset().filter(
            is_featured=True,
            display_on_website=True,
            status='published'
        ).order_by('display_order', '-published_at')

        # Apply pagination
        page = self.paginate_queryset(testimonials)
        if page is not None:
            serializer = TestimonialPublicSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = TestimonialPublicSerializer(testimonials, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def public(self, request):
        """Get all public testimonials"""
        testimonials = self.get_queryset().filter(
            display_on_website=True,
            status='published'
        ).order_by('-published_at')

        # Apply pagination
        page = self.paginate_queryset(testimonials)
        if page is not None:
            serializer = TestimonialPublicSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = TestimonialPublicSerializer(testimonials, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAdminUser])
    def stats(self, request):
        """Get testimonial statistics (admin only)"""
        queryset = self.get_queryset()

        stats = {
            'total_testimonials': queryset.count(),
            'pending_testimonials': queryset.filter(status='pending').count(),
            'approved_testimonials': queryset.filter(status='approved').count(),
            'published_testimonials': queryset.filter(status='published').count(),
            'rejected_testimonials': queryset.filter(status='rejected').count(),
            'featured_testimonials': queryset.filter(is_featured=True).count(),
        }

        # Rating statistics
        rating_stats = queryset.aggregate(
            average_rating=Avg('rating'),
            total_views=Count('views_count'),
            total_likes=Count('likes_count')
        )

        stats['average_rating'] = round(rating_stats['average_rating'] or 0, 2)
        stats['total_views'] = queryset.aggregate(total=Count('id'))['total'] or 0
        stats['total_likes'] = queryset.aggregate(total=Count('id'))['total'] or 0

        # Rating distribution
        rating_distribution = {}
        for rating in range(1, 6):
            count = queryset.filter(rating=rating).count()
            rating_distribution[str(rating)] = count

        stats['rating_distribution'] = rating_distribution

        # By type
        type_distribution = {}
        for choice_value, _ in Testimonial.TESTIMONIAL_TYPE_CHOICES:
            count = queryset.filter(testimonial_type=choice_value).count()
            if count > 0:
                type_distribution[choice_value] = count

        stats['type_distribution'] = type_distribution

        return Response(stats)

    @action(detail=True, methods=['post'])
    def increment_view(self, request, pk=None):
        """Increment view count for a testimonial"""
        testimonial = self.get_object()
        testimonial.increment_views()

        return Response({'detail': 'View count incremented.'})

    @action(detail=True, methods=['post'])
    def increment_like(self, request, pk=None):
        """Increment like count for a testimonial"""
        testimonial = self.get_object()
        testimonial.increment_likes()

        return Response({'detail': 'Like count incremented.'})


class TestimonialResponseViewSet(viewsets.ModelViewSet):
    """
    ViewSet for testimonial responses.

    Endpoints:
    - list: GET /api/v1/testimonials/responses/
    - create: POST /api/v1/testimonials/responses/
    - retrieve: GET /api/v1/testimonials/responses/{id}/
    - update: PATCH /api/v1/testimonials/responses/{id}/
    - destroy: DELETE /api/v1/testimonials/responses/{id}/
    """

    queryset = TestimonialResponse.objects.all()
    serializer_class = TestimonialResponseSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_fields = ['testimonial', 'author', 'display_on_website']
    ordering = ['-created_at']

    def get_queryset(self):
        """Optimize queryset"""
        return TestimonialResponse.objects.select_related('testimonial', 'author')
