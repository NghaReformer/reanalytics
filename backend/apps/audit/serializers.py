"""
Serializers for audit logging API.

Provides REST API serialization for audit logs and data access logs.
"""
from rest_framework import serializers
from apps.audit.models import AuditLog, DataAccessLog


class AuditLogSerializer(serializers.ModelSerializer):
    """Serializer for audit logs."""

    user_display = serializers.SerializerMethodField()
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    change_summary = serializers.SerializerMethodField()
    reviewed_by_email = serializers.EmailField(source='reviewed_by.email', read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            'id',
            'timestamp',
            'action',
            'action_display',
            'user',
            'user_email',
            'user_display',
            'ip_address',
            'user_agent',
            'resource_type',
            'resource_id',
            'resource_repr',
            'old_values',
            'new_values',
            'changes',
            'change_summary',
            'request_method',
            'request_path',
            'success',
            'error_message',
            'metadata',
            'severity',
            'severity_display',
            'reviewed',
            'reviewed_by',
            'reviewed_by_email',
            'reviewed_at',
            'review_notes',
        ]
        read_only_fields = [
            'id',
            'timestamp',
            'action',
            'user',
            'user_email',
            'ip_address',
            'user_agent',
            'resource_type',
            'resource_id',
            'resource_repr',
            'old_values',
            'new_values',
            'changes',
            'request_method',
            'request_path',
            'success',
            'error_message',
            'metadata',
            'severity',
        ]

    def get_user_display(self, obj):
        """Get user display name."""
        if obj.user:
            return obj.user_email
        return obj.user_email or 'System'

    def get_change_summary(self, obj):
        """Get human-readable change summary."""
        return obj.get_change_summary()


class AuditLogListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for audit log list view."""

    user_display = serializers.SerializerMethodField()
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            'id',
            'timestamp',
            'action',
            'action_display',
            'user_email',
            'user_display',
            'ip_address',
            'resource_type',
            'resource_id',
            'resource_repr',
            'success',
            'severity',
            'severity_display',
            'reviewed',
        ]

    def get_user_display(self, obj):
        """Get user display name."""
        return obj.user_email or 'System'


class DataAccessLogSerializer(serializers.ModelSerializer):
    """Serializer for data access logs."""

    user_display = serializers.SerializerMethodField()
    access_type_display = serializers.CharField(source='get_access_type_display', read_only=True)

    class Meta:
        model = DataAccessLog
        fields = [
            'id',
            'timestamp',
            'user',
            'user_email',
            'user_display',
            'ip_address',
            'resource_type',
            'resource_id',
            'resource_repr',
            'access_type',
            'access_type_display',
            'fields_accessed',
            'reason',
            'request_path',
            'metadata',
        ]
        read_only_fields = [
            'id',
            'timestamp',
            'user',
            'user_email',
            'ip_address',
            'resource_type',
            'resource_id',
            'resource_repr',
            'access_type',
            'fields_accessed',
            'reason',
            'request_path',
            'metadata',
        ]

    def get_user_display(self, obj):
        """Get user display name."""
        return obj.user_email or 'Unknown'


class AuditAnalyticsSerializer(serializers.Serializer):
    """Serializer for audit analytics data."""

    total_logs = serializers.IntegerField()
    failed_actions = serializers.IntegerField()
    security_events = serializers.IntegerField()
    critical_events = serializers.IntegerField()
    unreviewed_critical = serializers.IntegerField()
    top_users = serializers.ListField()
    top_actions = serializers.ListField()
    actions_by_day = serializers.ListField()
    severity_breakdown = serializers.DictField()


class AuditReviewSerializer(serializers.Serializer):
    """Serializer for reviewing audit logs."""

    review_notes = serializers.CharField(required=False, allow_blank=True)

    def update(self, instance, validated_data):
        """Mark audit log as reviewed."""
        from django.utils import timezone

        instance.reviewed = True
        instance.reviewed_by = self.context['request'].user
        instance.reviewed_at = timezone.now()
        instance.review_notes = validated_data.get('review_notes', '')
        instance.save()

        return instance
