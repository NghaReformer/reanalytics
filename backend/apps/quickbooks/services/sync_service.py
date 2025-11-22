"""
Sync Service for QuickBooks
Handles bidirectional synchronization between ReAnalytics and QuickBooks
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from decimal import Decimal

from django.db import transaction as db_transaction
from django.utils import timezone

from apps.customers.models import Customer
from apps.products.models import Product
from apps.transactions.models import Transaction
from apps.quickbooks.models import (
    QuickBooksConnection,
    QuickBooksEntityMapping,
    QuickBooksSyncLog
)
from .quickbooks_service import QuickBooksService, QuickBooksAPIError
from .mapping_service import MappingService

logger = logging.getLogger(__name__)


class SyncService:
    """
    Service for synchronizing data between ReAnalytics and QuickBooks.

    Handles:
    - Bidirectional sync
    - Conflict detection and resolution
    - Sync logging
    - Error handling
    """

    def __init__(self, connection: QuickBooksConnection):
        """
        Initialize sync service.

        Args:
            connection: QuickBooksConnection instance
        """
        self.connection = connection
        self.qb_service = QuickBooksService(connection)
        self.mapping_service = MappingService(connection)

    # ========== Customer Sync ==========

    def sync_customer_to_quickbooks(self, customer: Customer) -> Tuple[bool, str, Optional[str]]:
        """
        Sync customer to QuickBooks (create or update).

        Args:
            customer: Customer instance

        Returns:
            Tuple of (success, message, quickbooks_id)
        """
        try:
            # Check if customer already synced
            mapping = QuickBooksEntityMapping.objects.filter(
                connection=self.connection,
                entity_type='customer',
                local_entity_id=str(customer.id),
                is_active=True
            ).first()

            # Prepare customer data
            local_data = self.mapping_service.map_customer_to_quickbooks(customer)

            if mapping:
                # Update existing customer
                return self._update_customer_in_quickbooks(customer, mapping, local_data)
            else:
                # Create new customer
                return self._create_customer_in_quickbooks(customer, local_data)

        except Exception as e:
            logger.error(f"Error syncing customer {customer.id} to QuickBooks: {str(e)}")
            return False, f"Error: {str(e)}", None

    def _create_customer_in_quickbooks(
        self,
        customer: Customer,
        local_data: Dict[str, Any]
    ) -> Tuple[bool, str, Optional[str]]:
        """Create new customer in QuickBooks"""
        try:
            # Create in QuickBooks
            qb_customer = self.qb_service.create_customer(local_data)
            qb_id = qb_customer.get('Id')

            if not qb_id:
                return False, "Failed to get customer ID from QuickBooks", None

            # Create mapping
            mapping = self.mapping_service.get_or_create_mapping(
                entity_type='customer',
                local_entity_id=str(customer.id),
                quickbooks_id=qb_id,
                quickbooks_type='Customer',
                sync_direction=self.connection.sync_direction
            )

            # Update mapping with data
            self.mapping_service.update_mapping_data(
                mapping=mapping,
                local_data=local_data,
                quickbooks_data=qb_customer
            )

            mapping.mark_sync_success('Customer created in QuickBooks')

            logger.info(f"Created customer {customer.customer_number} in QuickBooks: {qb_id}")
            return True, f"Customer created in QuickBooks (ID: {qb_id})", qb_id

        except QuickBooksAPIError as e:
            return False, f"QuickBooks API Error: {str(e)}", None

    def _update_customer_in_quickbooks(
        self,
        customer: Customer,
        mapping: QuickBooksEntityMapping,
        local_data: Dict[str, Any]
    ) -> Tuple[bool, str, Optional[str]]:
        """Update existing customer in QuickBooks"""
        try:
            # Get current QuickBooks data
            qb_customer = self.qb_service.get_customer(mapping.quickbooks_id)

            if not qb_customer:
                # Customer deleted in QB, recreate
                mapping.is_active = False
                mapping.save()
                return self._create_customer_in_quickbooks(customer, local_data)

            # Add required fields for update
            local_data['Id'] = mapping.quickbooks_id
            local_data['SyncToken'] = qb_customer.get('SyncToken')

            # Update in QuickBooks
            updated_customer = self.qb_service.update_customer(local_data)

            # Update mapping
            self.mapping_service.update_mapping_data(
                mapping=mapping,
                local_data=local_data,
                quickbooks_data=updated_customer
            )

            mapping.mark_sync_success('Customer updated in QuickBooks')

            logger.info(f"Updated customer {customer.customer_number} in QuickBooks")
            return True, "Customer updated in QuickBooks", mapping.quickbooks_id

        except QuickBooksAPIError as e:
            mapping.mark_sync_failed(str(e))
            return False, f"QuickBooks API Error: {str(e)}", None

    def sync_customer_from_quickbooks(self, qb_customer_id: str) -> Tuple[bool, str, Optional[str]]:
        """
        Sync customer from QuickBooks to ReAnalytics (pull).

        Args:
            qb_customer_id: QuickBooks customer ID

        Returns:
            Tuple of (success, message, customer_id)
        """
        try:
            # Get QuickBooks customer
            qb_customer = self.qb_service.get_customer(qb_customer_id)

            if not qb_customer:
                return False, f"Customer {qb_customer_id} not found in QuickBooks", None

            # Check if already mapped
            mapping = QuickBooksEntityMapping.objects.filter(
                connection=self.connection,
                entity_type='customer',
                quickbooks_id=qb_customer_id,
                is_active=True
            ).first()

            if mapping:
                # Update existing customer
                customer = Customer.objects.get(id=mapping.local_entity_id)
                return self._update_customer_from_quickbooks(customer, qb_customer, mapping)
            else:
                # Create new customer
                return self._create_customer_from_quickbooks(qb_customer)

        except Exception as e:
            logger.error(f"Error syncing customer from QuickBooks: {str(e)}")
            return False, f"Error: {str(e)}", None

    def _create_customer_from_quickbooks(self, qb_customer: Dict[str, Any]) -> Tuple[bool, str, Optional[str]]:
        """Create new customer from QuickBooks data"""
        try:
            # Map QuickBooks data to ReAnalytics format
            customer_data = self.mapping_service.map_customer_from_quickbooks(qb_customer)

            # Generate customer number
            from uuid import uuid4
            customer_number = f"QB-{uuid4().hex[:8].upper()}"

            # Create customer
            with db_transaction.atomic():
                customer = Customer.objects.create(
                    customer_number=customer_number,
                    first_name=customer_data.get('first_name', ''),
                    last_name=customer_data.get('last_name', ''),
                    email=customer_data.get('email', ''),
                    phone=customer_data.get('phone', ''),
                    address=customer_data.get('address', ''),
                    city=customer_data.get('city', ''),
                    postal_code=customer_data.get('postal_code', ''),
                    notes=customer_data.get('notes', ''),
                    registration_source='quickbooks_import',
                    is_active=True
                )

                # Create mapping
                mapping = self.mapping_service.get_or_create_mapping(
                    entity_type='customer',
                    local_entity_id=str(customer.id),
                    quickbooks_id=qb_customer['Id'],
                    quickbooks_type='Customer',
                    sync_direction='from_qb'
                )

                # Update mapping data
                local_data = self.mapping_service.map_customer_to_quickbooks(customer)
                self.mapping_service.update_mapping_data(
                    mapping=mapping,
                    local_data=local_data,
                    quickbooks_data=qb_customer
                )

                mapping.mark_sync_success('Customer imported from QuickBooks')

            logger.info(f"Created customer {customer.customer_number} from QuickBooks")
            return True, f"Customer imported from QuickBooks", str(customer.id)

        except Exception as e:
            logger.error(f"Error creating customer from QuickBooks: {str(e)}")
            return False, f"Error: {str(e)}", None

    def _update_customer_from_quickbooks(
        self,
        customer: Customer,
        qb_customer: Dict[str, Any],
        mapping: QuickBooksEntityMapping
    ) -> Tuple[bool, str, Optional[str]]:
        """Update existing customer from QuickBooks data"""
        try:
            customer_data = self.mapping_service.map_customer_from_quickbooks(qb_customer)

            # Update customer fields
            customer.first_name = customer_data.get('first_name', customer.first_name)
            customer.last_name = customer_data.get('last_name', customer.last_name)
            customer.email = customer_data.get('email', customer.email)
            customer.phone = customer_data.get('phone', customer.phone)
            customer.address = customer_data.get('address', customer.address)
            customer.city = customer_data.get('city', customer.city)
            customer.postal_code = customer_data.get('postal_code', customer.postal_code)
            customer.save()

            # Update mapping
            local_data = self.mapping_service.map_customer_to_quickbooks(customer)
            self.mapping_service.update_mapping_data(
                mapping=mapping,
                local_data=local_data,
                quickbooks_data=qb_customer
            )

            mapping.mark_sync_success('Customer updated from QuickBooks')

            logger.info(f"Updated customer {customer.customer_number} from QuickBooks")
            return True, "Customer updated from QuickBooks", str(customer.id)

        except Exception as e:
            mapping.mark_sync_failed(str(e))
            return False, f"Error: {str(e)}", None

    # ========== Product Sync ==========

    def sync_product_to_quickbooks(self, product: Product) -> Tuple[bool, str, Optional[str]]:
        """
        Sync product to QuickBooks as Item.

        Args:
            product: Product instance

        Returns:
            Tuple of (success, message, quickbooks_id)
        """
        try:
            # Check if product already synced
            mapping = QuickBooksEntityMapping.objects.filter(
                connection=self.connection,
                entity_type='product',
                local_entity_id=str(product.id),
                is_active=True
            ).first()

            # Prepare product data
            local_data = self.mapping_service.map_product_to_quickbooks(product)

            if mapping:
                # Update existing item
                return self._update_product_in_quickbooks(product, mapping, local_data)
            else:
                # Create new item
                return self._create_product_in_quickbooks(product, local_data)

        except Exception as e:
            logger.error(f"Error syncing product {product.id} to QuickBooks: {str(e)}")
            return False, f"Error: {str(e)}", None

    def _create_product_in_quickbooks(
        self,
        product: Product,
        local_data: Dict[str, Any]
    ) -> Tuple[bool, str, Optional[str]]:
        """Create new product/item in QuickBooks"""
        try:
            # Create in QuickBooks
            qb_item = self.qb_service.create_item(local_data)
            qb_id = qb_item.get('Id')

            if not qb_id:
                return False, "Failed to get item ID from QuickBooks", None

            # Create mapping
            mapping = self.mapping_service.get_or_create_mapping(
                entity_type='product',
                local_entity_id=str(product.id),
                quickbooks_id=qb_id,
                quickbooks_type='Item',
                sync_direction=self.connection.sync_direction
            )

            # Update mapping with data
            self.mapping_service.update_mapping_data(
                mapping=mapping,
                local_data=local_data,
                quickbooks_data=qb_item
            )

            mapping.mark_sync_success('Product created in QuickBooks')

            logger.info(f"Created product {product.name} in QuickBooks: {qb_id}")
            return True, f"Product created in QuickBooks (ID: {qb_id})", qb_id

        except QuickBooksAPIError as e:
            return False, f"QuickBooks API Error: {str(e)}", None

    def _update_product_in_quickbooks(
        self,
        product: Product,
        mapping: QuickBooksEntityMapping,
        local_data: Dict[str, Any]
    ) -> Tuple[bool, str, Optional[str]]:
        """Update existing product in QuickBooks"""
        try:
            # Get current QuickBooks data
            qb_item = self.qb_service.get_item(mapping.quickbooks_id)

            if not qb_item:
                # Item deleted in QB, recreate
                mapping.is_active = False
                mapping.save()
                return self._create_product_in_quickbooks(product, local_data)

            # Add required fields for update
            local_data['Id'] = mapping.quickbooks_id
            local_data['SyncToken'] = qb_item.get('SyncToken')

            # Update in QuickBooks
            updated_item = self.qb_service.update_item(local_data)

            # Update mapping
            self.mapping_service.update_mapping_data(
                mapping=mapping,
                local_data=local_data,
                quickbooks_data=updated_item
            )

            mapping.mark_sync_success('Product updated in QuickBooks')

            logger.info(f"Updated product {product.name} in QuickBooks")
            return True, "Product updated in QuickBooks", mapping.quickbooks_id

        except QuickBooksAPIError as e:
            mapping.mark_sync_failed(str(e))
            return False, f"QuickBooks API Error: {str(e)}", None

    # ========== Invoice/Transaction Sync ==========

    def create_invoice_in_quickbooks(self, transaction: Transaction) -> Tuple[bool, str, Optional[str]]:
        """
        Create invoice in QuickBooks for transaction.

        Args:
            transaction: Transaction instance

        Returns:
            Tuple of (success, message, quickbooks_id)
        """
        try:
            # Check if already synced
            mapping = QuickBooksEntityMapping.objects.filter(
                connection=self.connection,
                entity_type='invoice',
                local_entity_id=str(transaction.id),
                is_active=True
            ).first()

            if mapping:
                return True, f"Invoice already exists (QB ID: {mapping.quickbooks_id})", mapping.quickbooks_id

            # Prepare invoice data
            invoice_data = self.mapping_service.map_transaction_to_invoice(transaction)

            # Create in QuickBooks
            qb_invoice = self.qb_service.create_invoice(invoice_data)
            qb_id = qb_invoice.get('Id')

            if not qb_id:
                return False, "Failed to get invoice ID from QuickBooks", None

            # Create mapping
            mapping = self.mapping_service.get_or_create_mapping(
                entity_type='invoice',
                local_entity_id=str(transaction.id),
                quickbooks_id=qb_id,
                quickbooks_type='Invoice',
                sync_direction='to_qb'
            )

            # Update mapping with data
            self.mapping_service.update_mapping_data(
                mapping=mapping,
                local_data=invoice_data,
                quickbooks_data=qb_invoice
            )

            mapping.mark_sync_success('Invoice created in QuickBooks')

            # Update transaction
            transaction.quickbooks_transaction_id = qb_id
            transaction.quickbooks_synced_at = timezone.now()
            transaction.quickbooks_sync_status = 'synced'
            transaction.save()

            logger.info(f"Created invoice for transaction {transaction.transaction_number}: {qb_id}")
            return True, f"Invoice created in QuickBooks (ID: {qb_id})", qb_id

        except ValueError as e:
            # Customer or product not synced
            return False, str(e), None
        except QuickBooksAPIError as e:
            return False, f"QuickBooks API Error: {str(e)}", None
        except Exception as e:
            logger.error(f"Error creating invoice in QuickBooks: {str(e)}")
            return False, f"Error: {str(e)}", None

    def record_payment_in_quickbooks(self, transaction: Transaction) -> Tuple[bool, str, Optional[str]]:
        """
        Record payment in QuickBooks for transaction.

        Args:
            transaction: Transaction instance (must have invoice already created)

        Returns:
            Tuple of (success, message, quickbooks_payment_id)
        """
        try:
            # Get invoice mapping
            invoice_mapping = QuickBooksEntityMapping.objects.filter(
                connection=self.connection,
                entity_type='invoice',
                local_entity_id=str(transaction.id),
                is_active=True
            ).first()

            if not invoice_mapping:
                return False, "Invoice must be created first", None

            # Check if payment already recorded
            payment_mapping = QuickBooksEntityMapping.objects.filter(
                connection=self.connection,
                entity_type='payment',
                local_entity_id=str(transaction.id),
                is_active=True
            ).first()

            if payment_mapping:
                return True, f"Payment already recorded (QB ID: {payment_mapping.quickbooks_id})", payment_mapping.quickbooks_id

            # Prepare payment data
            payment_data = self.mapping_service.map_payment_to_quickbooks(
                transaction=transaction,
                invoice_id=invoice_mapping.quickbooks_id
            )

            # Create payment in QuickBooks
            qb_payment = self.qb_service.create_payment(payment_data)
            qb_id = qb_payment.get('Id')

            if not qb_id:
                return False, "Failed to get payment ID from QuickBooks", None

            # Create mapping
            mapping = self.mapping_service.get_or_create_mapping(
                entity_type='payment',
                local_entity_id=str(transaction.id),
                quickbooks_id=qb_id,
                quickbooks_type='Payment',
                sync_direction='to_qb'
            )

            # Update mapping with data
            self.mapping_service.update_mapping_data(
                mapping=mapping,
                local_data=payment_data,
                quickbooks_data=qb_payment
            )

            mapping.mark_sync_success('Payment recorded in QuickBooks')

            logger.info(f"Recorded payment for transaction {transaction.transaction_number}: {qb_id}")
            return True, f"Payment recorded in QuickBooks (ID: {qb_id})", qb_id

        except ValueError as e:
            return False, str(e), None
        except QuickBooksAPIError as e:
            return False, f"QuickBooks API Error: {str(e)}", None
        except Exception as e:
            logger.error(f"Error recording payment in QuickBooks: {str(e)}")
            return False, f"Error: {str(e)}", None

    # ========== Batch Sync Operations ==========

    def sync_all_customers(self, direction: str = None) -> Dict[str, Any]:
        """
        Sync all customers based on connection sync direction.

        Args:
            direction: Override sync direction ('to_qb', 'from_qb', 'bidirectional')

        Returns:
            Sync results dictionary
        """
        sync_direction = direction or self.connection.sync_direction
        results = {
            'success_count': 0,
            'error_count': 0,
            'errors': []
        }

        if sync_direction in ['to_qb', 'bidirectional']:
            # Sync local customers to QuickBooks
            customers = Customer.objects.filter(is_active=True)

            for customer in customers:
                success, message, qb_id = self.sync_customer_to_quickbooks(customer)
                if success:
                    results['success_count'] += 1
                else:
                    results['error_count'] += 1
                    results['errors'].append({
                        'customer_id': str(customer.id),
                        'message': message
                    })

        if sync_direction in ['from_qb', 'bidirectional']:
            # Pull customers from QuickBooks
            try:
                qb_customers = self.qb_service.get_customers()

                for qb_customer in qb_customers:
                    qb_id = qb_customer.get('Id')
                    if qb_id:
                        success, message, customer_id = self.sync_customer_from_quickbooks(qb_id)
                        if success:
                            results['success_count'] += 1
                        else:
                            results['error_count'] += 1
                            results['errors'].append({
                                'quickbooks_id': qb_id,
                                'message': message
                            })

            except QuickBooksAPIError as e:
                results['error_count'] += 1
                results['errors'].append({
                    'message': f"Failed to fetch customers from QuickBooks: {str(e)}"
                })

        return results

    def sync_all_products(self, direction: str = None) -> Dict[str, Any]:
        """
        Sync all products based on connection sync direction.

        Args:
            direction: Override sync direction

        Returns:
            Sync results dictionary
        """
        sync_direction = direction or self.connection.sync_direction
        results = {
            'success_count': 0,
            'error_count': 0,
            'errors': []
        }

        if sync_direction in ['to_qb', 'bidirectional']:
            # Sync local products to QuickBooks
            products = Product.objects.filter(status='active')

            for product in products:
                success, message, qb_id = self.sync_product_to_quickbooks(product)
                if success:
                    results['success_count'] += 1
                else:
                    results['error_count'] += 1
                    results['errors'].append({
                        'product_id': str(product.id),
                        'message': message
                    })

        return results

    def sync_completed_transactions(self, limit: int = 100) -> Dict[str, Any]:
        """
        Sync completed transactions as invoices and payments.

        Args:
            limit: Maximum number of transactions to sync

        Returns:
            Sync results dictionary
        """
        results = {
            'invoices_created': 0,
            'payments_recorded': 0,
            'errors': []
        }

        # Get completed transactions not yet synced
        transactions = Transaction.objects.filter(
            status='completed',
            quickbooks_sync_status__in=['', 'pending', None]
        )[:limit]

        for transaction in transactions:
            # Create invoice
            invoice_success, invoice_message, invoice_id = self.create_invoice_in_quickbooks(transaction)

            if invoice_success:
                results['invoices_created'] += 1

                # Record payment
                payment_success, payment_message, payment_id = self.record_payment_in_quickbooks(transaction)

                if payment_success:
                    results['payments_recorded'] += 1
                else:
                    results['errors'].append({
                        'transaction_id': str(transaction.id),
                        'type': 'payment',
                        'message': payment_message
                    })
            else:
                results['errors'].append({
                    'transaction_id': str(transaction.id),
                    'type': 'invoice',
                    'message': invoice_message
                })

        return results
