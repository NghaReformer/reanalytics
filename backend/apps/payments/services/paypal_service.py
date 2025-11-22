"""
PayPal service for payment processing, customer management, subscriptions, and payouts
Provides a clean interface to PayPal REST API with error handling and logging
"""

import logging
import paypalrestsdk
from decimal import Decimal
from typing import Dict, Any, Optional, List
from datetime import datetime
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


class PayPalServiceError(Exception):
    """Base exception for PayPal service errors"""
    pass


class PayPalService:
    """
    Comprehensive PayPal service for payment operations
    Handles payments, subscriptions, products, plans, and payouts
    """

    _api_initialized = False

    @classmethod
    def initialize_api(cls):
        """
        Initialize PayPal SDK with credentials from settings
        Only initializes once
        """
        if not cls._api_initialized:
            mode = getattr(settings, 'PAYPAL_MODE', 'sandbox')
            client_id = getattr(settings, 'PAYPAL_CLIENT_ID', '')
            client_secret = getattr(settings, 'PAYPAL_CLIENT_SECRET', '')

            if not client_id or not client_secret:
                raise PayPalServiceError("PayPal credentials not configured in settings")

            paypalrestsdk.configure({
                'mode': mode,
                'client_id': client_id,
                'client_secret': client_secret
            })

            cls._api_initialized = True
            logger.info(f"PayPal SDK initialized in {mode} mode")

    def __init__(self):
        """Initialize PayPal SDK on service instantiation"""
        self.initialize_api()

    # ==================== ORDER MANAGEMENT ====================

    @staticmethod
    def create_order(
        amount: Decimal,
        currency: str = 'USD',
        description: Optional[str] = None,
        invoice_id: Optional[str] = None,
        return_url: Optional[str] = None,
        cancel_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a PayPal order for processing payment

        Args:
            amount: Order amount
            currency: Three-letter ISO currency code
            description: Description of the order
            invoice_id: Custom invoice ID
            return_url: Return URL after payment approval
            cancel_url: Cancel URL if payment is cancelled
            metadata: Additional metadata (custom_id, soft_descriptor)

        Returns:
            Dict with order details including order_id and approval_url
        """
        try:
            PayPalService.initialize_api()

            # Prepare purchase unit
            purchase_unit = {
                'amount': {
                    'currency_code': currency.upper(),
                    'value': str(amount)
                }
            }

            if description:
                purchase_unit['description'] = description

            if invoice_id:
                purchase_unit['invoice_id'] = invoice_id

            if metadata and metadata.get('custom_id'):
                purchase_unit['custom_id'] = metadata['custom_id']

            if metadata and metadata.get('soft_descriptor'):
                purchase_unit['soft_descriptor'] = metadata['soft_descriptor']

            # Prepare order data
            order_data = {
                'intent': 'CAPTURE',
                'purchase_units': [purchase_unit]
            }

            # Add application context for redirects
            if return_url or cancel_url:
                order_data['application_context'] = {}
                if return_url:
                    order_data['application_context']['return_url'] = return_url
                if cancel_url:
                    order_data['application_context']['cancel_url'] = cancel_url

            # Create order via SDK
            order = paypalrestsdk.Order(order_data)

            if order.create():
                logger.info(f"Created PayPal order: {order.id}")

                # Extract approval URL
                approval_url = None
                for link in order.links:
                    if link.rel == 'approve':
                        approval_url = link.href
                        break

                return {
                    'order_id': order.id,
                    'status': order.status,
                    'approval_url': approval_url,
                    'order': order.to_dict()
                }
            else:
                error_msg = f"Error creating order: {order.error}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error creating order: {str(e)}")
            raise PayPalServiceError(f"Failed to create order: {str(e)}")

    @staticmethod
    def get_order(order_id: str) -> Dict[str, Any]:
        """
        Retrieve order details

        Args:
            order_id: PayPal order ID

        Returns:
            Order details dictionary
        """
        try:
            PayPalService.initialize_api()

            order = paypalrestsdk.Order.find(order_id)

            if order:
                logger.info(f"Retrieved PayPal order: {order_id}")
                return order.to_dict()
            else:
                raise PayPalServiceError(f"Order {order_id} not found")

        except Exception as e:
            logger.error(f"PayPal error retrieving order: {str(e)}")
            raise PayPalServiceError(f"Failed to retrieve order: {str(e)}")

    @staticmethod
    def capture_order(order_id: str) -> Dict[str, Any]:
        """
        Capture an approved order

        Args:
            order_id: PayPal order ID to capture

        Returns:
            Capture details dictionary
        """
        try:
            PayPalService.initialize_api()

            order = paypalrestsdk.Order.find(order_id)

            if order.capture():
                logger.info(f"Captured PayPal order: {order_id}")
                return order.to_dict()
            else:
                error_msg = f"Error capturing order: {order.error}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error capturing order: {str(e)}")
            raise PayPalServiceError(f"Failed to capture order: {str(e)}")

    # ==================== PAYMENT CAPTURE MANAGEMENT ====================

    @staticmethod
    def get_capture(capture_id: str) -> Dict[str, Any]:
        """
        Retrieve capture details

        Args:
            capture_id: PayPal capture ID

        Returns:
            Capture details dictionary
        """
        try:
            PayPalService.initialize_api()

            capture = paypalrestsdk.Capture.find(capture_id)

            if capture:
                logger.info(f"Retrieved PayPal capture: {capture_id}")
                return capture.to_dict()
            else:
                raise PayPalServiceError(f"Capture {capture_id} not found")

        except Exception as e:
            logger.error(f"PayPal error retrieving capture: {str(e)}")
            raise PayPalServiceError(f"Failed to retrieve capture: {str(e)}")

    @staticmethod
    def refund_capture(
        capture_id: str,
        amount: Optional[Decimal] = None,
        currency: str = 'USD',
        note_to_payer: Optional[str] = None,
        invoice_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Refund a captured payment

        Args:
            capture_id: PayPal capture ID to refund
            amount: Amount to refund (None = full refund)
            currency: Three-letter ISO currency code
            note_to_payer: Note to the payer
            invoice_id: Invoice ID for the refund

        Returns:
            Refund details dictionary
        """
        try:
            PayPalService.initialize_api()

            capture = paypalrestsdk.Capture.find(capture_id)

            refund_data = {}

            if amount:
                refund_data['amount'] = {
                    'currency_code': currency.upper(),
                    'value': str(amount)
                }

            if note_to_payer:
                refund_data['note_to_payer'] = note_to_payer

            if invoice_id:
                refund_data['invoice_id'] = invoice_id

            refund = capture.refund(refund_data if refund_data else {})

            if refund.success():
                logger.info(f"Refunded PayPal capture: {capture_id}")
                return refund.to_dict()
            else:
                error_msg = f"Error refunding capture: {refund.error}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error refunding capture: {str(e)}")
            raise PayPalServiceError(f"Failed to refund capture: {str(e)}")

    # ==================== PRODUCT MANAGEMENT ====================

    @staticmethod
    def create_product(
        name: str,
        description: Optional[str] = None,
        product_type: str = 'SERVICE',
        category: str = 'SOFTWARE'
    ) -> Dict[str, Any]:
        """
        Create a product for subscription billing

        Args:
            name: Product name
            description: Product description
            product_type: PHYSICAL, DIGITAL, SERVICE
            category: Product category

        Returns:
            Product details dictionary
        """
        try:
            PayPalService.initialize_api()

            product_data = {
                'name': name,
                'type': product_type,
                'category': category
            }

            if description:
                product_data['description'] = description

            # Use API directly for products (SDK support may be limited)
            import requests
            access_token = PayPalService._get_access_token()

            api_url = 'https://api-m.paypal.com/v1/catalogs/products'
            if settings.PAYPAL_MODE == 'sandbox':
                api_url = 'https://api-m.sandbox.paypal.com/v1/catalogs/products'

            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }

            response = requests.post(api_url, json=product_data, headers=headers)

            if response.status_code in [200, 201]:
                product = response.json()
                logger.info(f"Created PayPal product: {product.get('id')}")
                return product
            else:
                error_msg = f"Error creating product: {response.text}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error creating product: {str(e)}")
            raise PayPalServiceError(f"Failed to create product: {str(e)}")

    @staticmethod
    def _get_access_token() -> str:
        """
        Get PayPal access token for API calls

        Returns:
            Access token string
        """
        import requests
        import base64

        client_id = settings.PAYPAL_CLIENT_ID
        client_secret = settings.PAYPAL_CLIENT_SECRET

        auth_url = 'https://api-m.paypal.com/v1/oauth2/token'
        if settings.PAYPAL_MODE == 'sandbox':
            auth_url = 'https://api-m.sandbox.paypal.com/v1/oauth2/token'

        auth_string = f"{client_id}:{client_secret}"
        auth_bytes = auth_string.encode('ascii')
        auth_b64 = base64.b64encode(auth_bytes).decode('ascii')

        headers = {
            'Authorization': f'Basic {auth_b64}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }

        data = {'grant_type': 'client_credentials'}

        response = requests.post(auth_url, headers=headers, data=data)

        if response.status_code == 200:
            return response.json()['access_token']
        else:
            raise PayPalServiceError(f"Failed to get access token: {response.text}")

    # ==================== BILLING PLAN MANAGEMENT ====================

    @staticmethod
    def create_billing_plan(
        product_id: str,
        name: str,
        description: str,
        amount: Decimal,
        currency: str = 'USD',
        interval_unit: str = 'MONTH',
        interval_count: int = 1,
        total_cycles: int = 0
    ) -> Dict[str, Any]:
        """
        Create a billing plan for subscriptions

        Args:
            product_id: PayPal product ID
            name: Plan name
            description: Plan description
            amount: Billing amount
            currency: Three-letter ISO currency code
            interval_unit: DAY, WEEK, MONTH, YEAR
            interval_count: Number of intervals
            total_cycles: Total billing cycles (0 = infinite)

        Returns:
            Billing plan details dictionary
        """
        try:
            PayPalService.initialize_api()
            import requests
            access_token = PayPalService._get_access_token()

            api_url = 'https://api-m.paypal.com/v1/billing/plans'
            if settings.PAYPAL_MODE == 'sandbox':
                api_url = 'https://api-m.sandbox.paypal.com/v1/billing/plans'

            plan_data = {
                'product_id': product_id,
                'name': name,
                'description': description,
                'status': 'ACTIVE',
                'billing_cycles': [
                    {
                        'frequency': {
                            'interval_unit': interval_unit,
                            'interval_count': interval_count
                        },
                        'tenure_type': 'REGULAR',
                        'sequence': 1,
                        'total_cycles': total_cycles,
                        'pricing_scheme': {
                            'fixed_price': {
                                'value': str(amount),
                                'currency_code': currency.upper()
                            }
                        }
                    }
                ],
                'payment_preferences': {
                    'auto_bill_outstanding': True,
                    'setup_fee_failure_action': 'CONTINUE',
                    'payment_failure_threshold': 3
                }
            }

            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }

            response = requests.post(api_url, json=plan_data, headers=headers)

            if response.status_code in [200, 201]:
                plan = response.json()
                logger.info(f"Created PayPal billing plan: {plan.get('id')}")
                return plan
            else:
                error_msg = f"Error creating billing plan: {response.text}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error creating billing plan: {str(e)}")
            raise PayPalServiceError(f"Failed to create billing plan: {str(e)}")

    # ==================== SUBSCRIPTION MANAGEMENT ====================

    @staticmethod
    def create_subscription(
        plan_id: str,
        return_url: Optional[str] = None,
        cancel_url: Optional[str] = None,
        custom_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a subscription

        Args:
            plan_id: PayPal billing plan ID
            return_url: Return URL after subscription approval
            cancel_url: Cancel URL if subscription is cancelled
            custom_id: Custom ID for tracking

        Returns:
            Subscription details dictionary with approval URL
        """
        try:
            PayPalService.initialize_api()
            import requests
            access_token = PayPalService._get_access_token()

            api_url = 'https://api-m.paypal.com/v1/billing/subscriptions'
            if settings.PAYPAL_MODE == 'sandbox':
                api_url = 'https://api-m.sandbox.paypal.com/v1/billing/subscriptions'

            subscription_data = {
                'plan_id': plan_id
            }

            if return_url or cancel_url:
                subscription_data['application_context'] = {}
                if return_url:
                    subscription_data['application_context']['return_url'] = return_url
                if cancel_url:
                    subscription_data['application_context']['cancel_url'] = cancel_url
                subscription_data['application_context']['user_action'] = 'SUBSCRIBE_NOW'

            if custom_id:
                subscription_data['custom_id'] = custom_id

            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }

            response = requests.post(api_url, json=subscription_data, headers=headers)

            if response.status_code in [200, 201]:
                subscription = response.json()
                logger.info(f"Created PayPal subscription: {subscription.get('id')}")

                # Extract approval URL
                approval_url = None
                for link in subscription.get('links', []):
                    if link.get('rel') == 'approve':
                        approval_url = link.get('href')
                        break

                return {
                    'subscription_id': subscription.get('id'),
                    'status': subscription.get('status'),
                    'approval_url': approval_url,
                    'subscription': subscription
                }
            else:
                error_msg = f"Error creating subscription: {response.text}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error creating subscription: {str(e)}")
            raise PayPalServiceError(f"Failed to create subscription: {str(e)}")

    @staticmethod
    def get_subscription(subscription_id: str) -> Dict[str, Any]:
        """
        Retrieve subscription details

        Args:
            subscription_id: PayPal subscription ID

        Returns:
            Subscription details dictionary
        """
        try:
            PayPalService.initialize_api()
            import requests
            access_token = PayPalService._get_access_token()

            api_url = f'https://api-m.paypal.com/v1/billing/subscriptions/{subscription_id}'
            if settings.PAYPAL_MODE == 'sandbox':
                api_url = f'https://api-m.sandbox.paypal.com/v1/billing/subscriptions/{subscription_id}'

            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }

            response = requests.get(api_url, headers=headers)

            if response.status_code == 200:
                subscription = response.json()
                logger.info(f"Retrieved PayPal subscription: {subscription_id}")
                return subscription
            else:
                error_msg = f"Error retrieving subscription: {response.text}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error retrieving subscription: {str(e)}")
            raise PayPalServiceError(f"Failed to retrieve subscription: {str(e)}")

    @staticmethod
    def cancel_subscription(
        subscription_id: str,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Cancel a subscription

        Args:
            subscription_id: PayPal subscription ID
            reason: Reason for cancellation

        Returns:
            Result dictionary
        """
        try:
            PayPalService.initialize_api()
            import requests
            access_token = PayPalService._get_access_token()

            api_url = f'https://api-m.paypal.com/v1/billing/subscriptions/{subscription_id}/cancel'
            if settings.PAYPAL_MODE == 'sandbox':
                api_url = f'https://api-m.sandbox.paypal.com/v1/billing/subscriptions/{subscription_id}/cancel'

            cancel_data = {}
            if reason:
                cancel_data['reason'] = reason

            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }

            response = requests.post(api_url, json=cancel_data, headers=headers)

            if response.status_code == 204:
                logger.info(f"Cancelled PayPal subscription: {subscription_id}")
                return {'success': True, 'subscription_id': subscription_id}
            else:
                error_msg = f"Error cancelling subscription: {response.text}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error cancelling subscription: {str(e)}")
            raise PayPalServiceError(f"Failed to cancel subscription: {str(e)}")

    @staticmethod
    def suspend_subscription(
        subscription_id: str,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Suspend a subscription

        Args:
            subscription_id: PayPal subscription ID
            reason: Reason for suspension

        Returns:
            Result dictionary
        """
        try:
            PayPalService.initialize_api()
            import requests
            access_token = PayPalService._get_access_token()

            api_url = f'https://api-m.paypal.com/v1/billing/subscriptions/{subscription_id}/suspend'
            if settings.PAYPAL_MODE == 'sandbox':
                api_url = f'https://api-m.sandbox.paypal.com/v1/billing/subscriptions/{subscription_id}/suspend'

            suspend_data = {}
            if reason:
                suspend_data['reason'] = reason

            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }

            response = requests.post(api_url, json=suspend_data, headers=headers)

            if response.status_code == 204:
                logger.info(f"Suspended PayPal subscription: {subscription_id}")
                return {'success': True, 'subscription_id': subscription_id}
            else:
                error_msg = f"Error suspending subscription: {response.text}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error suspending subscription: {str(e)}")
            raise PayPalServiceError(f"Failed to suspend subscription: {str(e)}")

    @staticmethod
    def activate_subscription(subscription_id: str, reason: Optional[str] = None) -> Dict[str, Any]:
        """
        Activate a suspended subscription

        Args:
            subscription_id: PayPal subscription ID
            reason: Reason for activation

        Returns:
            Result dictionary
        """
        try:
            PayPalService.initialize_api()
            import requests
            access_token = PayPalService._get_access_token()

            api_url = f'https://api-m.paypal.com/v1/billing/subscriptions/{subscription_id}/activate'
            if settings.PAYPAL_MODE == 'sandbox':
                api_url = f'https://api-m.sandbox.paypal.com/v1/billing/subscriptions/{subscription_id}/activate'

            activate_data = {}
            if reason:
                activate_data['reason'] = reason

            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }

            response = requests.post(api_url, json=activate_data, headers=headers)

            if response.status_code == 204:
                logger.info(f"Activated PayPal subscription: {subscription_id}")
                return {'success': True, 'subscription_id': subscription_id}
            else:
                error_msg = f"Error activating subscription: {response.text}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error activating subscription: {str(e)}")
            raise PayPalServiceError(f"Failed to activate subscription: {str(e)}")

    # ==================== PAYOUT MANAGEMENT ====================

    @staticmethod
    def create_payout(
        recipient_email: str,
        amount: Decimal,
        currency: str = 'USD',
        note: Optional[str] = None,
        sender_batch_id: Optional[str] = None,
        email_subject: Optional[str] = None,
        email_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a payout to recipient

        Args:
            recipient_email: Recipient's PayPal email
            amount: Payout amount
            currency: Three-letter ISO currency code
            note: Note to recipient
            sender_batch_id: Unique batch ID from sender
            email_subject: Email subject
            email_message: Email message

        Returns:
            Payout details dictionary
        """
        try:
            PayPalService.initialize_api()

            # Generate batch ID if not provided
            if not sender_batch_id:
                sender_batch_id = f"batch_{int(datetime.now().timestamp())}"

            payout_data = {
                'sender_batch_header': {
                    'sender_batch_id': sender_batch_id,
                    'email_subject': email_subject or 'You have a payout!',
                    'email_message': email_message or 'You have received a payout from ReAnalytics & Consulting.'
                },
                'items': [
                    {
                        'recipient_type': 'EMAIL',
                        'amount': {
                            'value': str(amount),
                            'currency': currency.upper()
                        },
                        'receiver': recipient_email,
                        'note': note or 'Commission payment',
                        'sender_item_id': f"item_{int(datetime.now().timestamp())}"
                    }
                ]
            }

            payout = paypalrestsdk.Payout(payout_data)

            if payout.create():
                logger.info(f"Created PayPal payout: {payout.batch_header.payout_batch_id}")
                return {
                    'batch_id': payout.batch_header.payout_batch_id,
                    'batch_status': payout.batch_header.batch_status,
                    'payout': payout.to_dict()
                }
            else:
                error_msg = f"Error creating payout: {payout.error}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error creating payout: {str(e)}")
            raise PayPalServiceError(f"Failed to create payout: {str(e)}")

    @staticmethod
    def get_payout(payout_batch_id: str) -> Dict[str, Any]:
        """
        Get payout batch details

        Args:
            payout_batch_id: PayPal payout batch ID

        Returns:
            Payout batch details dictionary
        """
        try:
            PayPalService.initialize_api()

            payout = paypalrestsdk.Payout.find(payout_batch_id)

            if payout:
                logger.info(f"Retrieved PayPal payout: {payout_batch_id}")
                return payout.to_dict()
            else:
                raise PayPalServiceError(f"Payout {payout_batch_id} not found")

        except Exception as e:
            logger.error(f"PayPal error retrieving payout: {str(e)}")
            raise PayPalServiceError(f"Failed to retrieve payout: {str(e)}")

    @staticmethod
    def get_payout_item(payout_item_id: str) -> Dict[str, Any]:
        """
        Get payout item details

        Args:
            payout_item_id: PayPal payout item ID

        Returns:
            Payout item details dictionary
        """
        try:
            PayPalService.initialize_api()

            payout_item = paypalrestsdk.PayoutItem.find(payout_item_id)

            if payout_item:
                logger.info(f"Retrieved PayPal payout item: {payout_item_id}")
                return payout_item.to_dict()
            else:
                raise PayPalServiceError(f"Payout item {payout_item_id} not found")

        except Exception as e:
            logger.error(f"PayPal error retrieving payout item: {str(e)}")
            raise PayPalServiceError(f"Failed to retrieve payout item: {str(e)}")

    @staticmethod
    def cancel_payout_item(payout_item_id: str) -> Dict[str, Any]:
        """
        Cancel an unclaimed payout item

        Args:
            payout_item_id: PayPal payout item ID

        Returns:
            Cancellation result dictionary
        """
        try:
            PayPalService.initialize_api()

            payout_item = paypalrestsdk.PayoutItem.find(payout_item_id)

            if payout_item.cancel():
                logger.info(f"Cancelled PayPal payout item: {payout_item_id}")
                return payout_item.to_dict()
            else:
                error_msg = f"Error cancelling payout item: {payout_item.error}"
                logger.error(error_msg)
                raise PayPalServiceError(error_msg)

        except Exception as e:
            logger.error(f"PayPal error cancelling payout item: {str(e)}")
            raise PayPalServiceError(f"Failed to cancel payout item: {str(e)}")

    # ==================== WEBHOOK UTILITIES ====================

    @staticmethod
    def verify_webhook_signature(
        transmission_id: str,
        transmission_time: str,
        webhook_id: str,
        event_body: str,
        cert_url: str,
        actual_signature: str,
        auth_algo: str
    ) -> bool:
        """
        Verify PayPal webhook signature

        Args:
            transmission_id: Transmission ID from headers
            transmission_time: Transmission time from headers
            webhook_id: Webhook ID from PayPal dashboard
            event_body: Raw webhook event body
            cert_url: Certificate URL from headers
            actual_signature: Signature from headers
            auth_algo: Algorithm from headers

        Returns:
            True if signature is valid, False otherwise
        """
        try:
            PayPalService.initialize_api()

            # Use PayPal SDK's verification
            return paypalrestsdk.WebhookEvent.verify(
                transmission_id=transmission_id,
                timestamp=transmission_time,
                webhook_id=webhook_id,
                event_body=event_body,
                cert_url=cert_url,
                actual_sig=actual_signature,
                auth_algo=auth_algo
            )

        except Exception as e:
            logger.error(f"Error verifying webhook signature: {str(e)}")
            return False
