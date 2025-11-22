"""
PayPal Webhook Signature Verification

Verifies webhook signatures from PayPal to ensure authenticity.
Implements PayPal's webhook verification protocol using their API.

References:
- https://developer.paypal.com/api/rest/webhooks/
- https://developer.paypal.com/docs/api-basics/notifications/webhooks/notification-messages/
"""

import logging
import requests
import json
from typing import Dict, Any
from django.conf import settings

logger = logging.getLogger(__name__)


class PayPalWebhookVerificationError(Exception):
    """Exception raised when PayPal webhook verification fails"""
    pass


class PayPalWebhookVerifier:
    """
    Verifies PayPal webhook signatures using PayPal's verification API.

    SECURITY: This is critical for preventing fraudulent webhook attacks.
    Always verify signatures before processing webhook events.
    """

    @staticmethod
    def get_verification_url() -> str:
        """
        Get the appropriate verification URL based on environment.

        Returns:
            str: PayPal API URL for webhook verification
        """
        mode = getattr(settings, 'PAYPAL_MODE', 'sandbox')

        if mode == 'live':
            return 'https://api-m.paypal.com/v1/notifications/verify-webhook-signature'
        else:
            return 'https://api-m.sandbox.paypal.com/v1/notifications/verify-webhook-signature'

    @staticmethod
    def get_access_token() -> str:
        """
        Get OAuth access token for API authentication.

        Returns:
            str: Access token

        Raises:
            PayPalWebhookVerificationError: If unable to obtain token
        """
        mode = getattr(settings, 'PAYPAL_MODE', 'sandbox')
        client_id = getattr(settings, 'PAYPAL_CLIENT_ID', '')
        client_secret = getattr(settings, 'PAYPAL_CLIENT_SECRET', '')

        if not client_id or not client_secret:
            raise PayPalWebhookVerificationError("PayPal credentials not configured")

        # Determine API URL
        if mode == 'live':
            token_url = 'https://api-m.paypal.com/v1/oauth2/token'
        else:
            token_url = 'https://api-m.sandbox.paypal.com/v1/oauth2/token'

        try:
            response = requests.post(
                token_url,
                auth=(client_id, client_secret),
                headers={
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                data='grant_type=client_credentials',
                timeout=10
            )

            response.raise_for_status()
            token_data = response.json()
            return token_data['access_token']

        except requests.RequestException as e:
            logger.error(f"Failed to get PayPal access token: {str(e)}")
            raise PayPalWebhookVerificationError(f"Failed to obtain access token: {str(e)}")

    @classmethod
    def verify_webhook_signature(
        cls,
        transmission_id: str,
        timestamp: str,
        webhook_id: str,
        event_body: str,
        cert_url: str,
        auth_algo: str,
        transmission_sig: str
    ) -> bool:
        """
        Verify PayPal webhook signature using PayPal's verification API.

        Args:
            transmission_id: PayPal-Transmission-Id header value
            timestamp: PayPal-Transmission-Time header value
            webhook_id: Webhook ID from PayPal dashboard
            event_body: Raw request body (as string)
            cert_url: PayPal-Cert-Url header value
            auth_algo: PayPal-Auth-Algo header value
            transmission_sig: PayPal-Transmission-Sig header value

        Returns:
            bool: True if signature is valid, False otherwise

        Raises:
            PayPalWebhookVerificationError: If verification fails due to errors
        """
        try:
            # Get access token
            access_token = cls.get_access_token()

            # Get verification URL
            verify_url = cls.get_verification_url()

            # Prepare verification payload
            verification_payload = {
                'transmission_id': transmission_id,
                'transmission_time': timestamp,
                'cert_url': cert_url,
                'auth_algo': auth_algo,
                'transmission_sig': transmission_sig,
                'webhook_id': webhook_id,
                'webhook_event': json.loads(event_body) if isinstance(event_body, str) else event_body
            }

            logger.info(f"Verifying PayPal webhook signature for transmission_id: {transmission_id}")

            # Call PayPal verification API
            response = requests.post(
                verify_url,
                json=verification_payload,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {access_token}'
                },
                timeout=10
            )

            response.raise_for_status()
            verification_result = response.json()

            # Check verification status
            verification_status = verification_result.get('verification_status', '')

            if verification_status == 'SUCCESS':
                logger.info(f"PayPal webhook signature verified successfully: {transmission_id}")
                return True
            else:
                logger.warning(
                    f"PayPal webhook signature verification failed: {transmission_id}, "
                    f"status: {verification_status}"
                )
                return False

        except requests.RequestException as e:
            logger.error(f"Error calling PayPal verification API: {str(e)}")
            raise PayPalWebhookVerificationError(f"Verification API error: {str(e)}")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in webhook body: {str(e)}")
            raise PayPalWebhookVerificationError(f"Invalid JSON: {str(e)}")

        except Exception as e:
            logger.error(f"Unexpected error verifying PayPal webhook: {str(e)}", exc_info=True)
            raise PayPalWebhookVerificationError(f"Unexpected error: {str(e)}")

    @classmethod
    def extract_verification_headers(cls, request) -> Dict[str, str]:
        """
        Extract required headers from Django request for verification.

        Args:
            request: Django HTTP request object

        Returns:
            Dict with extracted headers

        Raises:
            PayPalWebhookVerificationError: If required headers are missing
        """
        required_headers = [
            'HTTP_PAYPAL_TRANSMISSION_ID',
            'HTTP_PAYPAL_TRANSMISSION_TIME',
            'HTTP_PAYPAL_TRANSMISSION_SIG',
            'HTTP_PAYPAL_CERT_URL',
            'HTTP_PAYPAL_AUTH_ALGO',
        ]

        headers = {}
        missing_headers = []

        for header in required_headers:
            value = request.META.get(header)
            if not value:
                # Try alternative header format (with hyphens)
                alt_header = header.replace('_', '-')
                value = request.META.get(alt_header)

            if value:
                # Store with clean name
                clean_name = header.replace('HTTP_PAYPAL_', '').lower()
                headers[clean_name] = value
            else:
                missing_headers.append(header)

        if missing_headers:
            raise PayPalWebhookVerificationError(
                f"Missing required headers: {', '.join(missing_headers)}"
            )

        return headers

    @classmethod
    def verify_request(cls, request) -> bool:
        """
        Verify a Django request contains a valid PayPal webhook signature.

        Args:
            request: Django HTTP request object

        Returns:
            bool: True if signature is valid

        Raises:
            PayPalWebhookVerificationError: If verification fails
        """
        # Get webhook ID from settings
        webhook_id = getattr(settings, 'PAYPAL_WEBHOOK_ID', '')
        if not webhook_id:
            raise PayPalWebhookVerificationError(
                "PAYPAL_WEBHOOK_ID not configured in settings"
            )

        # Extract headers
        headers = cls.extract_verification_headers(request)

        # Get raw body
        event_body = request.body.decode('utf-8')

        # Verify signature
        return cls.verify_webhook_signature(
            transmission_id=headers['transmission_id'],
            timestamp=headers['transmission_time'],
            webhook_id=webhook_id,
            event_body=event_body,
            cert_url=headers['cert_url'],
            auth_algo=headers['auth_algo'],
            transmission_sig=headers['transmission_sig']
        )
