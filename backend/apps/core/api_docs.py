"""
API Documentation Utilities

This module provides common OpenAPI schema decorators, parameters, responses,
and utilities for documenting the ReAnalytics API with drf-spectacular.
"""

from typing import Any, Dict, List, Optional, Type
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
    OpenApiExample,
    OpenApiResponse,
    OpenApiTypes,
)
from drf_spectacular.types import OpenApiTypes as Types
from rest_framework import serializers


# ============================================================================
# Common Query Parameters
# ============================================================================

PAGINATION_PARAMETERS = [
    OpenApiParameter(
        name='page',
        type=int,
        location=OpenApiParameter.QUERY,
        description='Page number (default: 1)',
        required=False,
    ),
    OpenApiParameter(
        name='page_size',
        type=int,
        location=OpenApiParameter.QUERY,
        description='Items per page (default: 50, max: 100)',
        required=False,
    ),
]

DATE_RANGE_PARAMETERS = [
    OpenApiParameter(
        name='start_date',
        type=Types.DATE,
        location=OpenApiParameter.QUERY,
        description='Start date for filtering (format: YYYY-MM-DD)',
        required=False,
    ),
    OpenApiParameter(
        name='end_date',
        type=Types.DATE,
        location=OpenApiParameter.QUERY,
        description='End date for filtering (format: YYYY-MM-DD)',
        required=False,
    ),
]

SEARCH_PARAMETER = OpenApiParameter(
    name='search',
    type=str,
    location=OpenApiParameter.QUERY,
    description='Search term for text filtering',
    required=False,
)

ORDERING_PARAMETER = OpenApiParameter(
    name='ordering',
    type=str,
    location=OpenApiParameter.QUERY,
    description='Field to order results by (prefix with - for descending)',
    required=False,
)


# ============================================================================
# Common Response Schemas
# ============================================================================

ERROR_RESPONSES = {
    400: OpenApiResponse(
        description='Bad Request - Invalid input data',
        response={
            'type': 'object',
            'properties': {
                'detail': {'type': 'string'},
                'errors': {'type': 'object'},
            }
        }
    ),
    401: OpenApiResponse(
        description='Unauthorized - Invalid or missing authentication token',
        response={
            'type': 'object',
            'properties': {
                'detail': {'type': 'string', 'example': 'Authentication credentials were not provided.'}
            }
        }
    ),
    403: OpenApiResponse(
        description='Forbidden - Insufficient permissions',
        response={
            'type': 'object',
            'properties': {
                'detail': {'type': 'string', 'example': 'You do not have permission to perform this action.'}
            }
        }
    ),
    404: OpenApiResponse(
        description='Not Found - Resource does not exist',
        response={
            'type': 'object',
            'properties': {
                'detail': {'type': 'string', 'example': 'Not found.'}
            }
        }
    ),
    500: OpenApiResponse(
        description='Internal Server Error',
        response={
            'type': 'object',
            'properties': {
                'detail': {'type': 'string', 'example': 'An error occurred processing your request.'}
            }
        }
    ),
}

SUCCESS_RESPONSES = {
    200: OpenApiResponse(description='Success'),
    201: OpenApiResponse(description='Created'),
    204: OpenApiResponse(description='No Content - Success with no response body'),
}


# ============================================================================
# Common Examples
# ============================================================================

PAGINATION_RESPONSE_EXAMPLE = OpenApiExample(
    'Paginated Response',
    value={
        'count': 150,
        'next': 'http://api.example.com/api/v1/resource/?page=2',
        'previous': None,
        'results': []
    },
    response_only=True,
)

ERROR_EXAMPLE = OpenApiExample(
    'Validation Error',
    value={
        'email': ['This field is required.'],
        'password': ['This field is required.']
    },
    response_only=True,
)


# ============================================================================
# ViewSet Documentation Helpers
# ============================================================================

def document_list_endpoint(
    serializer_class: Type[serializers.Serializer],
    summary: str,
    description: str,
    parameters: Optional[List[OpenApiParameter]] = None,
    tags: Optional[List[str]] = None,
    examples: Optional[List[OpenApiExample]] = None,
) -> Dict[str, Any]:
    """
    Generate documentation for a list endpoint.

    Args:
        serializer_class: Serializer class for the response
        summary: Short summary of the endpoint
        description: Detailed description
        parameters: Additional query parameters
        tags: List of tags for grouping
        examples: Response examples

    Returns:
        Dictionary for extend_schema decorator
    """
    params = PAGINATION_PARAMETERS.copy()
    if parameters:
        params.extend(parameters)

    return {
        'summary': summary,
        'description': description,
        'parameters': params,
        'responses': {
            200: OpenApiResponse(
                response=serializer_class(many=True),
                examples=examples or [PAGINATION_RESPONSE_EXAMPLE],
            ),
            **ERROR_RESPONSES,
        },
        'tags': tags or [],
    }


def document_retrieve_endpoint(
    serializer_class: Type[serializers.Serializer],
    summary: str,
    description: str,
    tags: Optional[List[str]] = None,
    examples: Optional[List[OpenApiExample]] = None,
) -> Dict[str, Any]:
    """
    Generate documentation for a retrieve (detail) endpoint.

    Args:
        serializer_class: Serializer class for the response
        summary: Short summary of the endpoint
        description: Detailed description
        tags: List of tags for grouping
        examples: Response examples

    Returns:
        Dictionary for extend_schema decorator
    """
    return {
        'summary': summary,
        'description': description,
        'responses': {
            200: OpenApiResponse(
                response=serializer_class,
                examples=examples,
            ),
            **ERROR_RESPONSES,
        },
        'tags': tags or [],
    }


def document_create_endpoint(
    serializer_class: Type[serializers.Serializer],
    summary: str,
    description: str,
    tags: Optional[List[str]] = None,
    request_examples: Optional[List[OpenApiExample]] = None,
    response_examples: Optional[List[OpenApiExample]] = None,
) -> Dict[str, Any]:
    """
    Generate documentation for a create endpoint.

    Args:
        serializer_class: Serializer class for request/response
        summary: Short summary of the endpoint
        description: Detailed description
        tags: List of tags for grouping
        request_examples: Request body examples
        response_examples: Response examples

    Returns:
        Dictionary for extend_schema decorator
    """
    return {
        'summary': summary,
        'description': description,
        'request': serializer_class if not request_examples else OpenApiResponse(
            response=serializer_class,
            examples=request_examples,
        ),
        'responses': {
            201: OpenApiResponse(
                response=serializer_class,
                examples=response_examples,
            ),
            **ERROR_RESPONSES,
        },
        'tags': tags or [],
    }


def document_update_endpoint(
    serializer_class: Type[serializers.Serializer],
    summary: str,
    description: str,
    tags: Optional[List[str]] = None,
    examples: Optional[List[OpenApiExample]] = None,
) -> Dict[str, Any]:
    """
    Generate documentation for an update endpoint.

    Args:
        serializer_class: Serializer class for request/response
        summary: Short summary of the endpoint
        description: Detailed description
        tags: List of tags for grouping
        examples: Response examples

    Returns:
        Dictionary for extend_schema decorator
    """
    return {
        'summary': summary,
        'description': description,
        'request': serializer_class,
        'responses': {
            200: OpenApiResponse(
                response=serializer_class,
                examples=examples,
            ),
            **ERROR_RESPONSES,
        },
        'tags': tags or [],
    }


def document_delete_endpoint(
    summary: str,
    description: str,
    tags: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generate documentation for a delete endpoint.

    Args:
        summary: Short summary of the endpoint
        description: Detailed description
        tags: List of tags for grouping

    Returns:
        Dictionary for extend_schema decorator
    """
    return {
        'summary': summary,
        'description': description,
        'responses': {
            204: SUCCESS_RESPONSES[204],
            **ERROR_RESPONSES,
        },
        'tags': tags or [],
    }


# ============================================================================
# Status Filter Parameters
# ============================================================================

def status_parameter(choices: List[tuple]) -> OpenApiParameter:
    """
    Create a status filter parameter with provided choices.

    Args:
        choices: List of tuples with (value, label)

    Returns:
        OpenApiParameter for status filtering
    """
    return OpenApiParameter(
        name='status',
        type=str,
        location=OpenApiParameter.QUERY,
        description='Filter by status',
        enum=[choice[0] for choice in choices],
        required=False,
    )


# ============================================================================
# Custom Action Documentation
# ============================================================================

def document_custom_action(
    method: str,
    summary: str,
    description: str,
    request_serializer: Optional[Type[serializers.Serializer]] = None,
    response_serializer: Optional[Type[serializers.Serializer]] = None,
    tags: Optional[List[str]] = None,
    parameters: Optional[List[OpenApiParameter]] = None,
    examples: Optional[List[OpenApiExample]] = None,
) -> Dict[str, Any]:
    """
    Generate documentation for a custom action.

    Args:
        method: HTTP method (GET, POST, PUT, PATCH, DELETE)
        summary: Short summary of the action
        description: Detailed description
        request_serializer: Serializer for request body
        response_serializer: Serializer for response
        tags: List of tags for grouping
        parameters: Query parameters
        examples: Response examples

    Returns:
        Dictionary for extend_schema decorator
    """
    schema = {
        'summary': summary,
        'description': description,
        'tags': tags or [],
        'parameters': parameters or [],
    }

    if request_serializer:
        schema['request'] = request_serializer

    if response_serializer:
        schema['responses'] = {
            200: OpenApiResponse(
                response=response_serializer,
                examples=examples,
            ),
            **ERROR_RESPONSES,
        }
    else:
        schema['responses'] = {
            200: SUCCESS_RESPONSES[200],
            **ERROR_RESPONSES,
        }

    return schema


# ============================================================================
# Webhook Documentation
# ============================================================================

def document_webhook(
    summary: str,
    description: str,
    tags: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generate documentation for a webhook endpoint (no authentication).

    Args:
        summary: Short summary of the webhook
        description: Detailed description including event types
        tags: List of tags for grouping

    Returns:
        Dictionary for extend_schema decorator
    """
    return {
        'summary': summary,
        'description': description,
        'auth': [],  # No authentication for webhooks
        'request': {'application/json': object},
        'responses': {
            200: OpenApiResponse(
                description='Webhook received and processed',
                response={'type': 'object', 'properties': {'status': {'type': 'string'}}}
            ),
            400: OpenApiResponse(
                description='Invalid webhook signature or payload',
            ),
        },
        'tags': tags or [],
    }


# ============================================================================
# Bulk Operation Documentation
# ============================================================================

def document_bulk_operation(
    serializer_class: Type[serializers.Serializer],
    summary: str,
    description: str,
    tags: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generate documentation for bulk operations.

    Args:
        serializer_class: Serializer class for items
        summary: Short summary
        description: Detailed description
        tags: List of tags for grouping

    Returns:
        Dictionary for extend_schema decorator
    """
    return {
        'summary': summary,
        'description': description,
        'request': serializer_class(many=True),
        'responses': {
            200: OpenApiResponse(
                response={
                    'type': 'object',
                    'properties': {
                        'created': {'type': 'integer'},
                        'updated': {'type': 'integer'},
                        'failed': {'type': 'integer'},
                        'errors': {'type': 'array', 'items': {'type': 'object'}},
                    }
                },
            ),
            **ERROR_RESPONSES,
        },
        'tags': tags or [],
    }


# ============================================================================
# Filter Parameter Helpers
# ============================================================================

def uuid_filter_parameter(name: str, description: str) -> OpenApiParameter:
    """Create a UUID filter parameter."""
    return OpenApiParameter(
        name=name,
        type=Types.UUID,
        location=OpenApiParameter.QUERY,
        description=description,
        required=False,
    )


def boolean_filter_parameter(name: str, description: str) -> OpenApiParameter:
    """Create a boolean filter parameter."""
    return OpenApiParameter(
        name=name,
        type=bool,
        location=OpenApiParameter.QUERY,
        description=description,
        required=False,
    )


def decimal_filter_parameter(
    name: str,
    description: str,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
) -> OpenApiParameter:
    """Create a decimal/numeric filter parameter."""
    param = OpenApiParameter(
        name=name,
        type=Types.FLOAT,
        location=OpenApiParameter.QUERY,
        description=description,
        required=False,
    )
    return param
