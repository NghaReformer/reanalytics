"""
Tests for health check endpoints
"""

import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestHealthCheckEndpoints:
    """Test health check endpoints"""

    def test_health_check_endpoint_accessible(self, client):
        """Test that health check endpoint is accessible without authentication"""
        url = reverse('health-check')
        response = client.get(url)

        # Should return 200 or 503 (depending on services status)
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_503_SERVICE_UNAVAILABLE]
        assert 'status' in response.json()
        assert 'timestamp' in response.json()
        assert 'checks' in response.json()

    def test_health_check_structure(self, client):
        """Test that health check response has expected structure"""
        url = reverse('health-check')
        response = client.get(url)

        data = response.json()

        # Check required fields
        assert 'status' in data
        assert 'timestamp' in data
        assert 'checks' in data

        # Status should be healthy or unhealthy
        assert data['status'] in ['healthy', 'unhealthy']

        # Checks should contain expected components
        checks = data['checks']
        assert 'database' in checks
        assert 'redis' in checks

        # Each check should have a status
        assert 'status' in checks['database']
        assert 'status' in checks['redis']

    def test_health_check_database_check(self, client):
        """Test that database check is performed"""
        url = reverse('health-check')
        response = client.get(url)

        data = response.json()
        db_check = data['checks']['database']

        # Database should be healthy in test environment
        assert db_check['status'] in ['healthy', 'unhealthy']

        if db_check['status'] == 'healthy':
            assert 'message' in db_check
        else:
            assert 'error' in db_check

    def test_readiness_check_endpoint(self, client):
        """Test readiness check endpoint"""
        url = reverse('readiness-check')
        response = client.get(url)

        # Should return 200 or 503
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_503_SERVICE_UNAVAILABLE]

        data = response.json()
        assert 'status' in data

        if response.status_code == status.HTTP_200_OK:
            assert data['status'] == 'ready'
        else:
            assert data['status'] == 'not_ready'
            assert 'error' in data

    def test_liveness_check_endpoint(self, client):
        """Test liveness check endpoint"""
        url = reverse('liveness-check')
        response = client.get(url)

        # Should always return 200
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data['status'] == 'alive'
        assert 'timestamp' in data

    def test_health_checks_no_authentication_required(self, client):
        """Test that health check endpoints don't require authentication"""
        # All health check endpoints should be accessible without auth
        endpoints = [
            reverse('health-check'),
            reverse('readiness-check'),
            reverse('liveness-check'),
        ]

        for url in endpoints:
            response = client.get(url)
            # Should not return 401 or 403
            assert response.status_code not in [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN
            ]

    def test_health_check_response_time(self, client):
        """Test that health check responds quickly (< 2 seconds)"""
        import time

        url = reverse('readiness-check')
        start = time.time()
        response = client.get(url)
        duration = time.time() - start

        # Should respond within 2 seconds
        assert duration < 2.0
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_503_SERVICE_UNAVAILABLE]

    def test_health_check_returns_json(self, client):
        """Test that health check endpoints return JSON"""
        endpoints = [
            reverse('health-check'),
            reverse('readiness-check'),
            reverse('liveness-check'),
        ]

        for url in endpoints:
            response = client.get(url)
            assert response['Content-Type'] == 'application/json'

    def test_comprehensive_health_check_includes_optional_checks(self, client):
        """Test that comprehensive health check includes optional system checks"""
        url = reverse('health-check')
        response = client.get(url)

        data = response.json()
        checks = data['checks']

        # These checks might not always be available, but should be attempted
        # Just verify the structure exists
        assert isinstance(checks, dict)

        # If celery workers check exists, verify structure
        if 'celery_workers' in checks:
            assert 'status' in checks['celery_workers']

        # If disk space check exists, verify structure
        if 'disk_space' in checks:
            assert 'status' in checks['disk_space']
            if checks['disk_space']['status'] != 'unknown':
                assert 'free_gb' in checks['disk_space']
                assert 'total_gb' in checks['disk_space']
                assert 'percent_free' in checks['disk_space']

        # If memory check exists, verify structure
        if 'memory' in checks:
            assert 'status' in checks['memory']
            if checks['memory']['status'] not in ['unknown']:
                assert 'percent_used' in checks['memory']
