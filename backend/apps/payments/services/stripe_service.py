"""
Stripe service for payment processing, customer management, subscriptions, and payouts
Provides a clean interface to Stripe API with error handling and logging
"""

import logging
import stripe
from decimal import Decimal
from typing import Dict, Any, Optional, List
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

# Configure Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY
stripe.api_version = '2024-11-20.acacia'  # Use latest API version


class StripeServiceError(Exception):
    """Base exception for Stripe service errors"""
    pass


class StripeService:
    """
    Comprehensive Stripe service for payment operations
    Handles payments, customers, subscriptions, products, and payouts
    """

    # ==================== PAYMENT PROCESSING ====================

    @staticmethod
    def create_payment_intent(
        amount: Decimal,
        currency: str = 'usd',
        customer_id: Optional[str] = None,
        payment_method: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        description: Optional[str] = None,
        statement_descriptor: Optional[str] = None,
        capture_method: str = 'automatic',
        idempotency_key: Optional[str] = None
    ) -> stripe.PaymentIntent:
        """
        Create a payment intent

        Args:
            amount: Amount in the smallest currency unit (e.g., cents)
            currency: Three-letter ISO currency code
            customer_id: Stripe customer ID
            payment_method: Payment method ID to attach
            metadata: Additional metadata
            description: Description of the payment
            statement_descriptor: Text on customer's statement (max 22 chars)
            capture_method: 'automatic' or 'manual'
            idempotency_key: Unique key for idempotent requests

        Returns:
            stripe.PaymentIntent object
        """
        try:
            # Convert Decimal to integer cents
            amount_cents = int(amount * 100)

            params = {
                'amount': amount_cents,
                'currency': currency.lower(),
                'capture_method': capture_method,
            }

            if customer_id:
                params['customer'] = customer_id

            if payment_method:
                params['payment_method'] = payment_method
                params['confirm'] = True  # Auto-confirm if payment method provided

            if metadata:
                params['metadata'] = metadata

            if description:
                params['description'] = description

            if statement_descriptor:
                # Stripe limits to 22 characters
                params['statement_descriptor'] = statement_descriptor[:22]

            request_options = {}
            if idempotency_key:
                request_options['idempotency_key'] = idempotency_key

            payment_intent = stripe.PaymentIntent.create(**params, **request_options)

            logger.info(
                f"Created payment intent: {payment_intent.id} for "
                f"{amount} {currency}"
            )

            return payment_intent

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating payment intent: {str(e)}")
            raise StripeServiceError(f"Failed to create payment intent: {str(e)}")

    @staticmethod
    def confirm_payment(payment_intent_id: str) -> stripe.PaymentIntent:
        """
        Confirm a payment intent

        Args:
            payment_intent_id: Payment intent ID to confirm

        Returns:
            stripe.PaymentIntent object
        """
        try:
            payment_intent = stripe.PaymentIntent.confirm(payment_intent_id)

            logger.info(f"Confirmed payment intent: {payment_intent_id}")

            return payment_intent

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error confirming payment: {str(e)}")
            raise StripeServiceError(f"Failed to confirm payment: {str(e)}")

    @staticmethod
    def capture_payment(
        payment_intent_id: str,
        amount_to_capture: Optional[Decimal] = None
    ) -> stripe.PaymentIntent:
        """
        Capture an authorized payment

        Args:
            payment_intent_id: Payment intent ID to capture
            amount_to_capture: Amount to capture (None = full amount)

        Returns:
            stripe.PaymentIntent object
        """
        try:
            params = {}
            if amount_to_capture:
                params['amount_to_capture'] = int(amount_to_capture * 100)

            payment_intent = stripe.PaymentIntent.capture(
                payment_intent_id,
                **params
            )

            logger.info(f"Captured payment intent: {payment_intent_id}")

            return payment_intent

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error capturing payment: {str(e)}")
            raise StripeServiceError(f"Failed to capture payment: {str(e)}")

    @staticmethod
    def cancel_payment(payment_intent_id: str) -> stripe.PaymentIntent:
        """
        Cancel a payment intent

        Args:
            payment_intent_id: Payment intent ID to cancel

        Returns:
            stripe.PaymentIntent object
        """
        try:
            payment_intent = stripe.PaymentIntent.cancel(payment_intent_id)

            logger.info(f"Canceled payment intent: {payment_intent_id}")

            return payment_intent

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error canceling payment: {str(e)}")
            raise StripeServiceError(f"Failed to cancel payment: {str(e)}")

    @staticmethod
    def refund_payment(
        payment_intent_id: Optional[str] = None,
        charge_id: Optional[str] = None,
        amount: Optional[Decimal] = None,
        reason: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None
    ) -> stripe.Refund:
        """
        Refund a payment

        Args:
            payment_intent_id: Payment intent ID to refund
            charge_id: Charge ID to refund (alternative to payment_intent_id)
            amount: Amount to refund (None = full refund)
            reason: Reason for refund (duplicate, fraudulent, requested_by_customer)
            metadata: Additional metadata
            idempotency_key: Unique key for idempotent requests

        Returns:
            stripe.Refund object
        """
        try:
            params = {}

            if payment_intent_id:
                params['payment_intent'] = payment_intent_id
            elif charge_id:
                params['charge'] = charge_id
            else:
                raise StripeServiceError("Either payment_intent_id or charge_id required")

            if amount:
                params['amount'] = int(amount * 100)

            if reason:
                params['reason'] = reason

            if metadata:
                params['metadata'] = metadata

            request_options = {}
            if idempotency_key:
                request_options['idempotency_key'] = idempotency_key

            refund = stripe.Refund.create(**params, **request_options)

            logger.info(
                f"Created refund: {refund.id} for payment {payment_intent_id or charge_id}"
            )

            return refund

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating refund: {str(e)}")
            raise StripeServiceError(f"Failed to create refund: {str(e)}")

    @staticmethod
    def get_payment_intent(payment_intent_id: str) -> stripe.PaymentIntent:
        """
        Retrieve a payment intent

        Args:
            payment_intent_id: Payment intent ID

        Returns:
            stripe.PaymentIntent object
        """
        try:
            return stripe.PaymentIntent.retrieve(payment_intent_id)
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error retrieving payment intent: {str(e)}")
            raise StripeServiceError(f"Failed to retrieve payment intent: {str(e)}")

    # ==================== CUSTOMER MANAGEMENT ====================

    @staticmethod
    def create_customer(
        email: str,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        payment_method: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ) -> stripe.Customer:
        """
        Create a Stripe customer

        Args:
            email: Customer email
            name: Customer name
            phone: Customer phone
            description: Customer description
            metadata: Additional metadata
            payment_method: Default payment method ID
            idempotency_key: Unique key for idempotent requests

        Returns:
            stripe.Customer object
        """
        try:
            params = {'email': email}

            if name:
                params['name'] = name

            if phone:
                params['phone'] = phone

            if description:
                params['description'] = description

            if metadata:
                params['metadata'] = metadata

            if payment_method:
                params['payment_method'] = payment_method
                params['invoice_settings'] = {
                    'default_payment_method': payment_method
                }

            request_options = {}
            if idempotency_key:
                request_options['idempotency_key'] = idempotency_key

            customer = stripe.Customer.create(**params, **request_options)

            logger.info(f"Created Stripe customer: {customer.id} ({email})")

            return customer

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating customer: {str(e)}")
            raise StripeServiceError(f"Failed to create customer: {str(e)}")

    @staticmethod
    def update_customer(
        customer_id: str,
        email: Optional[str] = None,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        default_payment_method: Optional[str] = None
    ) -> stripe.Customer:
        """
        Update a Stripe customer

        Args:
            customer_id: Stripe customer ID
            email: Customer email
            name: Customer name
            phone: Customer phone
            description: Customer description
            metadata: Additional metadata
            default_payment_method: Default payment method ID

        Returns:
            stripe.Customer object
        """
        try:
            params = {}

            if email:
                params['email'] = email

            if name:
                params['name'] = name

            if phone:
                params['phone'] = phone

            if description:
                params['description'] = description

            if metadata:
                params['metadata'] = metadata

            if default_payment_method:
                params['invoice_settings'] = {
                    'default_payment_method': default_payment_method
                }

            customer = stripe.Customer.modify(customer_id, **params)

            logger.info(f"Updated Stripe customer: {customer_id}")

            return customer

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error updating customer: {str(e)}")
            raise StripeServiceError(f"Failed to update customer: {str(e)}")

    @staticmethod
    def get_customer(customer_id: str) -> stripe.Customer:
        """
        Retrieve a Stripe customer

        Args:
            customer_id: Stripe customer ID

        Returns:
            stripe.Customer object
        """
        try:
            return stripe.Customer.retrieve(customer_id)
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error retrieving customer: {str(e)}")
            raise StripeServiceError(f"Failed to retrieve customer: {str(e)}")

    @staticmethod
    def delete_customer(customer_id: str) -> stripe.Customer:
        """
        Delete a Stripe customer

        Args:
            customer_id: Stripe customer ID

        Returns:
            stripe.Customer object
        """
        try:
            customer = stripe.Customer.delete(customer_id)

            logger.info(f"Deleted Stripe customer: {customer_id}")

            return customer

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error deleting customer: {str(e)}")
            raise StripeServiceError(f"Failed to delete customer: {str(e)}")

    @staticmethod
    def attach_payment_method(
        payment_method_id: str,
        customer_id: str
    ) -> stripe.PaymentMethod:
        """
        Attach a payment method to a customer

        Args:
            payment_method_id: Payment method ID
            customer_id: Stripe customer ID

        Returns:
            stripe.PaymentMethod object
        """
        try:
            payment_method = stripe.PaymentMethod.attach(
                payment_method_id,
                customer=customer_id
            )

            logger.info(
                f"Attached payment method {payment_method_id} to customer {customer_id}"
            )

            return payment_method

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error attaching payment method: {str(e)}")
            raise StripeServiceError(f"Failed to attach payment method: {str(e)}")

    @staticmethod
    def list_payment_methods(
        customer_id: str,
        type: str = 'card',
        limit: int = 10
    ) -> List[stripe.PaymentMethod]:
        """
        List payment methods for a customer

        Args:
            customer_id: Stripe customer ID
            type: Payment method type (card, bank_account, etc.)
            limit: Maximum number of results

        Returns:
            List of stripe.PaymentMethod objects
        """
        try:
            payment_methods = stripe.PaymentMethod.list(
                customer=customer_id,
                type=type,
                limit=limit
            )

            return payment_methods.data

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error listing payment methods: {str(e)}")
            raise StripeServiceError(f"Failed to list payment methods: {str(e)}")

    # ==================== SUBSCRIPTION MANAGEMENT ====================

    @staticmethod
    def create_subscription(
        customer_id: str,
        price_id: str,
        metadata: Optional[Dict[str, Any]] = None,
        trial_period_days: Optional[int] = None,
        payment_behavior: str = 'default_incomplete',
        proration_behavior: str = 'create_prorations',
        idempotency_key: Optional[str] = None
    ) -> stripe.Subscription:
        """
        Create a subscription

        Args:
            customer_id: Stripe customer ID
            price_id: Stripe price ID
            metadata: Additional metadata
            trial_period_days: Number of trial days
            payment_behavior: Payment behavior setting
            proration_behavior: Proration behavior
            idempotency_key: Unique key for idempotent requests

        Returns:
            stripe.Subscription object
        """
        try:
            params = {
                'customer': customer_id,
                'items': [{'price': price_id}],
                'payment_behavior': payment_behavior,
                'proration_behavior': proration_behavior,
                'expand': ['latest_invoice.payment_intent'],
            }

            if metadata:
                params['metadata'] = metadata

            if trial_period_days:
                params['trial_period_days'] = trial_period_days

            request_options = {}
            if idempotency_key:
                request_options['idempotency_key'] = idempotency_key

            subscription = stripe.Subscription.create(**params, **request_options)

            logger.info(
                f"Created subscription: {subscription.id} for customer {customer_id}"
            )

            return subscription

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating subscription: {str(e)}")
            raise StripeServiceError(f"Failed to create subscription: {str(e)}")

    @staticmethod
    def update_subscription(
        subscription_id: str,
        price_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        proration_behavior: str = 'create_prorations',
        payment_behavior: str = 'allow_incomplete'
    ) -> stripe.Subscription:
        """
        Update a subscription

        Args:
            subscription_id: Stripe subscription ID
            price_id: New price ID (to change plan)
            metadata: Additional metadata
            proration_behavior: Proration behavior
            payment_behavior: Payment behavior setting

        Returns:
            stripe.Subscription object
        """
        try:
            params = {
                'proration_behavior': proration_behavior,
                'payment_behavior': payment_behavior,
            }

            if price_id:
                # Get current subscription to update items
                current_sub = stripe.Subscription.retrieve(subscription_id)
                params['items'] = [{
                    'id': current_sub['items']['data'][0].id,
                    'price': price_id,
                }]

            if metadata:
                params['metadata'] = metadata

            subscription = stripe.Subscription.modify(subscription_id, **params)

            logger.info(f"Updated subscription: {subscription_id}")

            return subscription

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error updating subscription: {str(e)}")
            raise StripeServiceError(f"Failed to update subscription: {str(e)}")

    @staticmethod
    def cancel_subscription(
        subscription_id: str,
        at_period_end: bool = False,
        prorate: bool = False
    ) -> stripe.Subscription:
        """
        Cancel a subscription

        Args:
            subscription_id: Stripe subscription ID
            at_period_end: If True, cancel at end of current period
            prorate: If True, issue prorated refund

        Returns:
            stripe.Subscription object
        """
        try:
            if at_period_end:
                # Cancel at period end
                subscription = stripe.Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True
                )
                logger.info(
                    f"Scheduled cancellation for subscription {subscription_id} "
                    f"at period end"
                )
            else:
                # Cancel immediately
                params = {}
                if prorate:
                    params['prorate'] = True

                subscription = stripe.Subscription.delete(
                    subscription_id,
                    **params
                )
                logger.info(f"Canceled subscription immediately: {subscription_id}")

            return subscription

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error canceling subscription: {str(e)}")
            raise StripeServiceError(f"Failed to cancel subscription: {str(e)}")

    @staticmethod
    def pause_subscription(subscription_id: str) -> stripe.Subscription:
        """
        Pause a subscription

        Args:
            subscription_id: Stripe subscription ID

        Returns:
            stripe.Subscription object
        """
        try:
            subscription = stripe.Subscription.modify(
                subscription_id,
                pause_collection={'behavior': 'mark_uncollectible'}
            )

            logger.info(f"Paused subscription: {subscription_id}")

            return subscription

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error pausing subscription: {str(e)}")
            raise StripeServiceError(f"Failed to pause subscription: {str(e)}")

    @staticmethod
    def resume_subscription(subscription_id: str) -> stripe.Subscription:
        """
        Resume a paused subscription

        Args:
            subscription_id: Stripe subscription ID

        Returns:
            stripe.Subscription object
        """
        try:
            subscription = stripe.Subscription.modify(
                subscription_id,
                pause_collection=''  # Empty string removes pause
            )

            logger.info(f"Resumed subscription: {subscription_id}")

            return subscription

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error resuming subscription: {str(e)}")
            raise StripeServiceError(f"Failed to resume subscription: {str(e)}")

    @staticmethod
    def get_subscription(subscription_id: str) -> stripe.Subscription:
        """
        Retrieve a subscription

        Args:
            subscription_id: Stripe subscription ID

        Returns:
            stripe.Subscription object
        """
        try:
            return stripe.Subscription.retrieve(subscription_id)
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error retrieving subscription: {str(e)}")
            raise StripeServiceError(f"Failed to retrieve subscription: {str(e)}")

    # ==================== PRODUCT & PRICE MANAGEMENT ====================

    @staticmethod
    def create_product(
        name: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        active: bool = True
    ) -> stripe.Product:
        """
        Create a product in Stripe

        Args:
            name: Product name
            description: Product description
            metadata: Additional metadata
            active: Whether product is active

        Returns:
            stripe.Product object
        """
        try:
            params = {
                'name': name,
                'active': active,
            }

            if description:
                params['description'] = description

            if metadata:
                params['metadata'] = metadata

            product = stripe.Product.create(**params)

            logger.info(f"Created Stripe product: {product.id} ({name})")

            return product

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating product: {str(e)}")
            raise StripeServiceError(f"Failed to create product: {str(e)}")

    @staticmethod
    def create_price(
        product_id: str,
        amount: Decimal,
        currency: str = 'usd',
        interval: Optional[str] = None,
        interval_count: int = 1,
        metadata: Optional[Dict[str, Any]] = None
    ) -> stripe.Price:
        """
        Create a price for a product

        Args:
            product_id: Stripe product ID
            amount: Price amount
            currency: Three-letter ISO currency code
            interval: Billing interval (day, week, month, year) - None for one-time
            interval_count: Number of intervals between billings
            metadata: Additional metadata

        Returns:
            stripe.Price object
        """
        try:
            params = {
                'product': product_id,
                'unit_amount': int(amount * 100),
                'currency': currency.lower(),
            }

            if interval:
                params['recurring'] = {
                    'interval': interval,
                    'interval_count': interval_count,
                }

            if metadata:
                params['metadata'] = metadata

            price = stripe.Price.create(**params)

            logger.info(
                f"Created Stripe price: {price.id} for product {product_id}"
            )

            return price

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating price: {str(e)}")
            raise StripeServiceError(f"Failed to create price: {str(e)}")

    @staticmethod
    def update_product(
        product_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        active: Optional[bool] = None
    ) -> stripe.Product:
        """
        Update a product

        Args:
            product_id: Stripe product ID
            name: Product name
            description: Product description
            metadata: Additional metadata
            active: Whether product is active

        Returns:
            stripe.Product object
        """
        try:
            params = {}

            if name:
                params['name'] = name

            if description:
                params['description'] = description

            if metadata:
                params['metadata'] = metadata

            if active is not None:
                params['active'] = active

            product = stripe.Product.modify(product_id, **params)

            logger.info(f"Updated Stripe product: {product_id}")

            return product

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error updating product: {str(e)}")
            raise StripeServiceError(f"Failed to update product: {str(e)}")

    @staticmethod
    def archive_product(product_id: str) -> stripe.Product:
        """
        Archive a product (set active=False)

        Args:
            product_id: Stripe product ID

        Returns:
            stripe.Product object
        """
        try:
            product = stripe.Product.modify(product_id, active=False)

            logger.info(f"Archived Stripe product: {product_id}")

            return product

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error archiving product: {str(e)}")
            raise StripeServiceError(f"Failed to archive product: {str(e)}")

    # ==================== PAYOUT MANAGEMENT ====================

    @staticmethod
    def create_payout(
        amount: Decimal,
        currency: str = 'usd',
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        destination: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ) -> stripe.Payout:
        """
        Create a payout

        Args:
            amount: Payout amount
            currency: Three-letter ISO currency code
            description: Description of payout
            metadata: Additional metadata
            destination: Bank account or card ID
            idempotency_key: Unique key for idempotent requests

        Returns:
            stripe.Payout object
        """
        try:
            params = {
                'amount': int(amount * 100),
                'currency': currency.lower(),
            }

            if description:
                params['description'] = description

            if metadata:
                params['metadata'] = metadata

            if destination:
                params['destination'] = destination

            request_options = {}
            if idempotency_key:
                request_options['idempotency_key'] = idempotency_key

            payout = stripe.Payout.create(**params, **request_options)

            logger.info(f"Created payout: {payout.id} for {amount} {currency}")

            return payout

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating payout: {str(e)}")
            raise StripeServiceError(f"Failed to create payout: {str(e)}")

    @staticmethod
    def get_payout_status(payout_id: str) -> stripe.Payout:
        """
        Get payout status

        Args:
            payout_id: Stripe payout ID

        Returns:
            stripe.Payout object
        """
        try:
            return stripe.Payout.retrieve(payout_id)
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error retrieving payout: {str(e)}")
            raise StripeServiceError(f"Failed to retrieve payout: {str(e)}")

    @staticmethod
    def list_payouts(limit: int = 10) -> List[stripe.Payout]:
        """
        List recent payouts

        Args:
            limit: Maximum number of payouts to return

        Returns:
            List of stripe.Payout objects
        """
        try:
            payouts = stripe.Payout.list(limit=limit)
            return payouts.data
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error listing payouts: {str(e)}")
            raise StripeServiceError(f"Failed to list payouts: {str(e)}")

    @staticmethod
    def cancel_payout(payout_id: str) -> stripe.Payout:
        """
        Cancel a payout

        Args:
            payout_id: Stripe payout ID

        Returns:
            stripe.Payout object
        """
        try:
            payout = stripe.Payout.cancel(payout_id)

            logger.info(f"Canceled payout: {payout_id}")

            return payout

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error canceling payout: {str(e)}")
            raise StripeServiceError(f"Failed to cancel payout: {str(e)}")

    # ==================== WEBHOOK UTILITIES ====================

    @staticmethod
    def construct_event(
        payload: bytes,
        sig_header: str,
        webhook_secret: str
    ) -> stripe.Event:
        """
        Verify and construct a webhook event

        Args:
            payload: Raw request body
            sig_header: Stripe signature header
            webhook_secret: Webhook secret from Stripe dashboard

        Returns:
            stripe.Event object

        Raises:
            stripe.error.SignatureVerificationError: If signature is invalid
        """
        try:
            event = stripe.Webhook.construct_event(
                payload,
                sig_header,
                webhook_secret
            )
            return event
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid webhook signature: {str(e)}")
            raise
