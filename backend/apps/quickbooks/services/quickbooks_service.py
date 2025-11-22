"""
QuickBooks Service Layer
Handles OAuth 2.0 authentication and API communication with QuickBooks Online
"""

import logging
import time
import hashlib
import hmac
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.utils import timezone
from django.core.cache import cache

from apps.quickbooks.models import QuickBooksConnection

logger = logging.getLogger(__name__)


class QuickBooksAPIError(Exception):
    """Custom exception for QuickBooks API errors"""
    pass


class QuickBooksRateLimitError(Exception):
    """Rate limit exceeded"""
    pass


class QuickBooksService:
    """
    QuickBooks API service with OAuth 2.0 flow and API operations.

    Note: This implementation is designed to work with the official
    QuickBooks Python SDK or direct API calls. Install the intuitlib-oauth2-client
    package for production use.
    """

    # API Endpoints
    AUTH_URL_PRODUCTION = 'https://appcenter.intuit.com/connect/oauth2'
    AUTH_URL_SANDBOX = 'https://appcenter.intuit.com/connect/oauth2'
    TOKEN_URL = 'https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer'
    REVOKE_URL = 'https://developer.api.intuit.com/v2/oauth2/tokens/revoke'
    API_BASE_URL_PRODUCTION = 'https://quickbooks.api.intuit.com/v3/company'
    API_BASE_URL_SANDBOX = 'https://sandbox-quickbooks.api.intuit.com/v3/company'

    # Rate limits
    MAX_REQUESTS_PER_MINUTE = 500
    MAX_REQUESTS_PER_DAY = 10000

    def __init__(self, connection: Optional[QuickBooksConnection] = None):
        """
        Initialize QuickBooks service.

        Args:
            connection: QuickBooksConnection instance (optional)
        """
        self.connection = connection
        self.client_id = settings.QUICKBOOKS_CLIENT_ID
        self.client_secret = settings.QUICKBOOKS_CLIENT_SECRET
        self.redirect_uri = settings.QUICKBOOKS_REDIRECT_URI
        self.environment = settings.QUICKBOOKS_ENVIRONMENT

        if not self.client_id or not self.client_secret:
            raise ValueError(
                "QuickBooks credentials not configured. "
                "Set QUICKBOOKS_CLIENT_ID and QUICKBOOKS_CLIENT_SECRET in settings."
            )

    @property
    def api_base_url(self) -> str:
        """Get API base URL based on environment"""
        if self.environment == 'production':
            return self.API_BASE_URL_PRODUCTION
        return self.API_BASE_URL_SANDBOX

    @property
    def auth_url(self) -> str:
        """Get OAuth authorization URL"""
        return self.AUTH_URL_PRODUCTION if self.environment == 'production' else self.AUTH_URL_SANDBOX

    def get_authorization_url(self, state: str = None, scopes: List[str] = None) -> str:
        """
        Generate OAuth 2.0 authorization URL.

        Args:
            state: CSRF state token
            scopes: OAuth scopes (default: accounting)

        Returns:
            Authorization URL
        """
        if scopes is None:
            scopes = ['com.intuit.quickbooks.accounting']

        params = {
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'response_type': 'code',
            'scope': ' '.join(scopes),
            'state': state or self._generate_state_token()
        }

        return f"{self.auth_url}?{urlencode(params)}"

    def exchange_code_for_tokens(self, authorization_code: str, realm_id: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access and refresh tokens.

        Args:
            authorization_code: OAuth authorization code from callback
            realm_id: QuickBooks company/realm ID

        Returns:
            Token response dictionary

        Raises:
            QuickBooksAPIError: If token exchange fails
        """
        try:
            response = requests.post(
                self.TOKEN_URL,
                headers={
                    'Accept': 'application/json',
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                auth=(self.client_id, self.client_secret),
                data={
                    'grant_type': 'authorization_code',
                    'code': authorization_code,
                    'redirect_uri': self.redirect_uri,
                },
                timeout=30
            )

            if response.status_code != 200:
                logger.error(f"Token exchange failed: {response.status_code} - {response.text}")
                raise QuickBooksAPIError(f"Token exchange failed: {response.text}")

            token_data = response.json()

            # Store tokens in connection
            if self.connection:
                self._update_connection_tokens(token_data, realm_id)

            return token_data

        except requests.RequestException as e:
            logger.error(f"Token exchange request failed: {str(e)}")
            raise QuickBooksAPIError(f"Token exchange request failed: {str(e)}")

    def refresh_access_token(self) -> Dict[str, Any]:
        """
        Refresh access token using refresh token.

        Returns:
            New token response

        Raises:
            QuickBooksAPIError: If refresh fails
        """
        if not self.connection:
            raise ValueError("Connection required for token refresh")

        if not self.connection.refresh_token:
            raise ValueError("No refresh token available")

        try:
            response = requests.post(
                self.TOKEN_URL,
                headers={
                    'Accept': 'application/json',
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                auth=(self.client_id, self.client_secret),
                data={
                    'grant_type': 'refresh_token',
                    'refresh_token': self.connection.refresh_token,
                },
                timeout=30
            )

            if response.status_code != 200:
                logger.error(f"Token refresh failed: {response.status_code} - {response.text}")

                # Check if refresh token is invalid/expired
                if response.status_code == 400:
                    self.connection.status = 'expired'
                    self.connection.status_message = 'Refresh token expired. Re-authorization required.'
                    self.connection.save()

                raise QuickBooksAPIError(f"Token refresh failed: {response.text}")

            token_data = response.json()
            self._update_connection_tokens(token_data, self.connection.realm_id)

            logger.info(f"Access token refreshed for realm {self.connection.realm_id}")
            return token_data

        except requests.RequestException as e:
            logger.error(f"Token refresh request failed: {str(e)}")
            raise QuickBooksAPIError(f"Token refresh request failed: {str(e)}")

    def revoke_token(self) -> bool:
        """
        Revoke the refresh token (disconnects from QuickBooks).

        Returns:
            True if successful
        """
        if not self.connection or not self.connection.refresh_token:
            return False

        try:
            response = requests.post(
                self.REVOKE_URL,
                headers={
                    'Accept': 'application/json',
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                auth=(self.client_id, self.client_secret),
                data={
                    'token': self.connection.refresh_token,
                },
                timeout=30
            )

            if response.status_code == 200:
                logger.info(f"Token revoked for realm {self.connection.realm_id}")
                return True
            else:
                logger.error(f"Token revocation failed: {response.status_code}")
                return False

        except requests.RequestException as e:
            logger.error(f"Token revocation request failed: {str(e)}")
            return False

    def _update_connection_tokens(self, token_data: Dict[str, Any], realm_id: str):
        """
        Update connection with new token data.

        Args:
            token_data: Token response from QuickBooks
            realm_id: Company ID
        """
        if not self.connection:
            return

        expires_in = token_data.get('expires_in', 3600)
        refresh_expires_in = token_data.get('x_refresh_token_expires_in', 8640000)  # 100 days

        self.connection.realm_id = realm_id
        self.connection.access_token = token_data['access_token']
        self.connection.refresh_token = token_data.get('refresh_token', self.connection.refresh_token)
        self.connection.access_token_expires_at = timezone.now() + timedelta(seconds=expires_in)
        self.connection.refresh_token_expires_at = timezone.now() + timedelta(seconds=refresh_expires_in)
        self.connection.status = 'active'
        self.connection.status_message = 'Connected successfully'
        self.connection.connected_at = timezone.now()
        self.connection.environment = self.environment
        self.connection.save()

        logger.info(f"Connection tokens updated for realm {realm_id}")

    def ensure_valid_token(self):
        """
        Ensure access token is valid, refresh if needed.

        Raises:
            QuickBooksAPIError: If token refresh fails
        """
        if not self.connection:
            raise ValueError("Connection required")

        # Check if token needs refresh (within 5 minutes of expiry)
        if self.connection.needs_token_refresh():
            logger.info(f"Access token expiring soon, refreshing for realm {self.connection.realm_id}")
            self.refresh_access_token()

        # Check if refresh token is expired
        if self.connection.is_refresh_token_expired():
            self.connection.status = 'expired'
            self.connection.status_message = 'Refresh token expired. Re-authorization required.'
            self.connection.save()
            raise QuickBooksAPIError("Refresh token expired. Re-authorization required.")

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with authorization"""
        self.ensure_valid_token()
        return {
            'Authorization': f'Bearer {self.connection.access_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }

    def _check_rate_limit(self):
        """
        Check and enforce rate limits.

        Raises:
            QuickBooksRateLimitError: If rate limit exceeded
        """
        if not self.connection:
            return

        # Check daily limit
        if self.connection.api_calls_today >= self.MAX_REQUESTS_PER_DAY:
            raise QuickBooksRateLimitError("Daily API call limit reached")

        # Check per-minute limit using cache
        cache_key = f"qb_rate_limit_{self.connection.id}"
        call_count = cache.get(cache_key, 0)

        if call_count >= self.MAX_REQUESTS_PER_MINUTE:
            raise QuickBooksRateLimitError("Per-minute rate limit reached")

        # Increment counters
        cache.set(cache_key, call_count + 1, 60)  # Reset after 1 minute
        self.connection.increment_api_calls()

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        retries: int = 3
    ) -> Dict[str, Any]:
        """
        Make API request with automatic retry and rate limiting.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path
            data: Request body data
            params: URL parameters
            retries: Number of retry attempts

        Returns:
            Response JSON

        Raises:
            QuickBooksAPIError: On API error
            QuickBooksRateLimitError: On rate limit
        """
        self._check_rate_limit()

        url = f"{self.api_base_url}/{self.connection.realm_id}/{endpoint}"
        headers = self._get_headers()

        for attempt in range(retries):
            try:
                response = requests.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=data,
                    params=params,
                    timeout=30
                )

                # Handle rate limiting with exponential backoff
                if response.status_code == 429:
                    if attempt < retries - 1:
                        wait_time = 2 ** attempt
                        logger.warning(f"Rate limited, waiting {wait_time}s before retry")
                        time.sleep(wait_time)
                        continue
                    raise QuickBooksRateLimitError("Rate limit exceeded after retries")

                # Handle token expiry
                if response.status_code == 401:
                    logger.info("Token expired, attempting refresh")
                    self.refresh_access_token()
                    headers = self._get_headers()
                    continue

                # Handle other errors
                if response.status_code >= 400:
                    error_msg = self._parse_error_response(response)
                    logger.error(f"API request failed: {error_msg}")
                    raise QuickBooksAPIError(error_msg)

                return response.json()

            except requests.RequestException as e:
                if attempt < retries - 1:
                    wait_time = 2 ** attempt
                    logger.warning(f"Request failed, retrying in {wait_time}s: {str(e)}")
                    time.sleep(wait_time)
                    continue
                raise QuickBooksAPIError(f"Request failed after {retries} attempts: {str(e)}")

        raise QuickBooksAPIError("Request failed after all retries")

    def _parse_error_response(self, response: requests.Response) -> str:
        """Parse error response from QuickBooks API"""
        try:
            error_data = response.json()
            if 'Fault' in error_data:
                fault = error_data['Fault']
                if 'Error' in fault and len(fault['Error']) > 0:
                    error = fault['Error'][0]
                    return f"{error.get('Message', 'Unknown error')} (Code: {error.get('code', 'N/A')})"
            return f"HTTP {response.status_code}: {error_data}"
        except Exception:
            return f"HTTP {response.status_code}: {response.text}"

    # ========== Query Operations ==========

    def query(self, query: str, max_results: int = 1000) -> List[Dict[str, Any]]:
        """
        Execute a QuickBooks SQL-like query.

        Args:
            query: SQL-like query string (e.g., "SELECT * FROM Customer")
            max_results: Maximum results to return

        Returns:
            List of entity dictionaries
        """
        params = {'query': query}
        if max_results:
            params['maxResults'] = max_results

        response = self._make_request('GET', 'query', params=params)

        query_response = response.get('QueryResponse', {})
        # Get first key that's not 'startPosition' or 'maxResults'
        for key in query_response:
            if key not in ['startPosition', 'maxResults']:
                return query_response.get(key, [])

        return []

    def get_entity(self, entity_type: str, entity_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a single entity by ID.

        Args:
            entity_type: Entity type (Customer, Item, Invoice, etc.)
            entity_id: QuickBooks entity ID

        Returns:
            Entity dictionary or None
        """
        try:
            response = self._make_request('GET', f"{entity_type}/{entity_id}")
            return response.get(entity_type)
        except QuickBooksAPIError:
            return None

    def create_entity(self, entity_type: str, entity_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new entity in QuickBooks.

        Args:
            entity_type: Entity type (Customer, Item, Invoice, etc.)
            entity_data: Entity data dictionary

        Returns:
            Created entity dictionary
        """
        response = self._make_request('POST', entity_type.lower(), data=entity_data)
        return response.get(entity_type, {})

    def update_entity(self, entity_type: str, entity_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update an existing entity in QuickBooks.

        Args:
            entity_type: Entity type (Customer, Item, Invoice, etc.)
            entity_data: Entity data dictionary (must include Id and SyncToken)

        Returns:
            Updated entity dictionary
        """
        if 'Id' not in entity_data or 'SyncToken' not in entity_data:
            raise ValueError("Entity data must include Id and SyncToken for updates")

        response = self._make_request('POST', entity_type.lower(), data=entity_data)
        return response.get(entity_type, {})

    def delete_entity(self, entity_type: str, entity_id: str, sync_token: str) -> bool:
        """
        Delete an entity (soft delete in QuickBooks).

        Args:
            entity_type: Entity type
            entity_id: Entity ID
            sync_token: Current sync token

        Returns:
            True if successful
        """
        params = {'operation': 'delete'}
        data = {
            'Id': entity_id,
            'SyncToken': sync_token
        }

        try:
            self._make_request('POST', entity_type.lower(), data=data, params=params)
            return True
        except QuickBooksAPIError:
            return False

    # ========== Company Info ==========

    def get_company_info(self) -> Dict[str, Any]:
        """Get QuickBooks company information"""
        response = self._make_request('GET', 'companyinfo/1')
        return response.get('CompanyInfo', {})

    # ========== Customer Operations ==========

    def get_customers(self, max_results: int = 1000) -> List[Dict[str, Any]]:
        """Get all customers"""
        return self.query(f"SELECT * FROM Customer MAXRESULTS {max_results}")

    def get_customer(self, customer_id: str) -> Optional[Dict[str, Any]]:
        """Get customer by ID"""
        return self.get_entity('Customer', customer_id)

    def create_customer(self, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new customer"""
        return self.create_entity('Customer', customer_data)

    def update_customer(self, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing customer"""
        return self.update_entity('Customer', customer_data)

    # ========== Item (Product) Operations ==========

    def get_items(self, max_results: int = 1000) -> List[Dict[str, Any]]:
        """Get all items/products"""
        return self.query(f"SELECT * FROM Item MAXRESULTS {max_results}")

    def get_item(self, item_id: str) -> Optional[Dict[str, Any]]:
        """Get item by ID"""
        return self.get_entity('Item', item_id)

    def create_item(self, item_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new item"""
        return self.create_entity('Item', item_data)

    def update_item(self, item_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing item"""
        return self.update_entity('Item', item_data)

    # ========== Invoice Operations ==========

    def get_invoices(self, max_results: int = 1000) -> List[Dict[str, Any]]:
        """Get all invoices"""
        return self.query(f"SELECT * FROM Invoice MAXRESULTS {max_results}")

    def get_invoice(self, invoice_id: str) -> Optional[Dict[str, Any]]:
        """Get invoice by ID"""
        return self.get_entity('Invoice', invoice_id)

    def create_invoice(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new invoice"""
        return self.create_entity('Invoice', invoice_data)

    def update_invoice(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing invoice"""
        return self.update_entity('Invoice', invoice_data)

    # ========== Payment Operations ==========

    def get_payments(self, max_results: int = 1000) -> List[Dict[str, Any]]:
        """Get all payments"""
        return self.query(f"SELECT * FROM Payment MAXRESULTS {max_results}")

    def get_payment(self, payment_id: str) -> Optional[Dict[str, Any]]:
        """Get payment by ID"""
        return self.get_entity('Payment', payment_id)

    def create_payment(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new payment"""
        return self.create_entity('Payment', payment_data)

    # ========== Utility Methods ==========

    def _generate_state_token(self) -> str:
        """Generate CSRF state token"""
        import secrets
        return secrets.token_urlsafe(32)

    def test_connection(self) -> Dict[str, Any]:
        """
        Test the QuickBooks connection.

        Returns:
            Dict with status and details
        """
        try:
            company_info = self.get_company_info()
            return {
                'success': True,
                'company_name': company_info.get('CompanyName'),
                'company_id': self.connection.realm_id,
                'environment': self.environment,
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    @staticmethod
    def verify_webhook_signature(payload: bytes, signature: str, verifier_token: str) -> bool:
        """
        Verify QuickBooks webhook signature.

        Args:
            payload: Raw webhook payload bytes
            signature: Signature from intuit-signature header
            verifier_token: Webhook verifier token from settings

        Returns:
            True if signature is valid
        """
        try:
            computed_signature = hmac.new(
                verifier_token.encode('utf-8'),
                payload,
                hashlib.sha256
            ).hexdigest()

            return hmac.compare_digest(signature, computed_signature)
        except Exception as e:
            logger.error(f"Webhook signature verification failed: {str(e)}")
            return False
