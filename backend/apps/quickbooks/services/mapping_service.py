"""
Mapping Service for QuickBooks
Handles bidirectional mapping between ReAnalytics and QuickBooks entities
"""

import logging
import hashlib
import json
from typing import Dict, Any, Optional
from decimal import Decimal

from django.utils import timezone

from apps.customers.models import Customer
from apps.products.models import Product
from apps.transactions.models import Transaction
from apps.quickbooks.models import QuickBooksEntityMapping, QuickBooksConnection

logger = logging.getLogger(__name__)


class MappingService:
    """
    Service for mapping entities between ReAnalytics and QuickBooks.

    Handles:
    - Data transformation
    - Field mapping
    - Data validation
    - Hash generation for change detection
    """

    def __init__(self, connection: QuickBooksConnection):
        """
        Initialize mapping service.

        Args:
            connection: QuickBooksConnection instance
        """
        self.connection = connection

    # ========== Customer Mapping ==========

    def map_customer_to_quickbooks(self, customer: Customer) -> Dict[str, Any]:
        """
        Map ReAnalytics Customer to QuickBooks Customer format.

        Args:
            customer: Customer instance

        Returns:
            QuickBooks Customer data dictionary
        """
        qb_customer = {
            'DisplayName': self._get_customer_display_name(customer),
            'GivenName': customer.first_name,
            'FamilyName': customer.last_name,
            'CompanyName': '',
            'PrimaryEmailAddr': {
                'Address': customer.email
            } if customer.email else None,
            'PrimaryPhone': {
                'FreeFormNumber': customer.phone
            } if customer.phone else None,
        }

        # Add billing address
        if any([customer.address, customer.city, customer.postal_code]):
            qb_customer['BillAddr'] = {
                'Line1': customer.address or '',
                'City': customer.city or '',
                'PostalCode': customer.postal_code or '',
                'Country': customer.country.name if customer.country else '',
            }

        # Add notes
        if customer.notes:
            qb_customer['Notes'] = customer.notes[:4000]  # QB limit

        # Add custom fields for tracking
        qb_customer['CustomField'] = [
            {
                'DefinitionId': '1',
                'Name': 'ReAnalytics ID',
                'Type': 'StringType',
                'StringValue': str(customer.id)
            }
        ]

        # Remove None values
        return self._clean_dict(qb_customer)

    def map_customer_from_quickbooks(self, qb_customer: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map QuickBooks Customer to ReAnalytics Customer format.

        Args:
            qb_customer: QuickBooks Customer dictionary

        Returns:
            ReAnalytics Customer data dictionary
        """
        email_addr = qb_customer.get('PrimaryEmailAddr', {})
        phone = qb_customer.get('PrimaryPhone', {})
        bill_addr = qb_customer.get('BillAddr', {})

        customer_data = {
            'first_name': qb_customer.get('GivenName', ''),
            'last_name': qb_customer.get('FamilyName', ''),
            'email': email_addr.get('Address', '') if email_addr else '',
            'phone': phone.get('FreeFormNumber', '') if phone else '',
            'address': bill_addr.get('Line1', '') if bill_addr else '',
            'city': bill_addr.get('City', '') if bill_addr else '',
            'postal_code': bill_addr.get('PostalCode', '') if bill_addr else '',
            'notes': qb_customer.get('Notes', ''),
        }

        return self._clean_dict(customer_data)

    def _get_customer_display_name(self, customer: Customer) -> str:
        """
        Generate QuickBooks-compatible display name for customer.

        Args:
            customer: Customer instance

        Returns:
            Display name string
        """
        base_name = customer.get_full_name()

        # Ensure uniqueness by checking existing mappings
        existing = QuickBooksEntityMapping.objects.filter(
            connection=self.connection,
            entity_type='customer',
            local_entity_id=str(customer.id)
        ).first()

        if existing and existing.quickbooks_data_snapshot:
            return existing.quickbooks_data_snapshot.get('DisplayName', base_name)

        # Check if name exists in QuickBooks
        # If duplicate, append customer number
        return f"{base_name} ({customer.customer_number})"

    # ========== Product/Item Mapping ==========

    def map_product_to_quickbooks(self, product: Product) -> Dict[str, Any]:
        """
        Map ReAnalytics Product to QuickBooks Item format.

        Args:
            product: Product instance

        Returns:
            QuickBooks Item data dictionary
        """
        # Get current price
        current_price = product.prices.filter(is_current=True).first()

        qb_item = {
            'Name': product.name[:100],  # QB limit
            'Description': product.description[:4000] if product.description else '',
            'Type': self._map_product_type_to_qb(product.product_type),
            'Active': product.status == 'active',
        }

        # Add income account (required for sales items)
        # Note: This should be configurable in connection settings
        income_account_id = self.connection.config.get('default_income_account_id', '79')
        qb_item['IncomeAccountRef'] = {
            'value': income_account_id
        }

        # Add pricing if available
        if current_price:
            qb_item['UnitPrice'] = float(current_price.amount)

        # Add SKU from metadata if available
        if product.metadata.get('sku'):
            qb_item['Sku'] = product.metadata['sku']

        # Add custom fields
        qb_item['CustomField'] = [
            {
                'DefinitionId': '1',
                'Name': 'ReAnalytics ID',
                'Type': 'StringType',
                'StringValue': str(product.id)
            }
        ]

        return self._clean_dict(qb_item)

    def map_product_from_quickbooks(self, qb_item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map QuickBooks Item to ReAnalytics Product format.

        Args:
            qb_item: QuickBooks Item dictionary

        Returns:
            ReAnalytics Product data dictionary
        """
        product_data = {
            'name': qb_item.get('Name', ''),
            'description': qb_item.get('Description', ''),
            'status': 'active' if qb_item.get('Active', True) else 'archived',
        }

        # Extract price
        if 'UnitPrice' in qb_item:
            product_data['unit_price'] = Decimal(str(qb_item['UnitPrice']))

        # Extract SKU
        if 'Sku' in qb_item:
            product_data['sku'] = qb_item['Sku']

        return self._clean_dict(product_data)

    def _map_product_type_to_qb(self, product_type: str) -> str:
        """
        Map ReAnalytics product type to QuickBooks item type.

        Args:
            product_type: ReAnalytics product type

        Returns:
            QuickBooks item type
        """
        mapping = {
            'course': 'Service',
            'service': 'Service',
            'product': 'NonInventory',
            'certification': 'Service',
        }
        return mapping.get(product_type, 'Service')

    # ========== Invoice/Transaction Mapping ==========

    def map_transaction_to_invoice(self, transaction: Transaction) -> Dict[str, Any]:
        """
        Map ReAnalytics Transaction to QuickBooks Invoice.

        Args:
            transaction: Transaction instance

        Returns:
            QuickBooks Invoice data dictionary
        """
        # Get or create customer mapping
        customer_mapping = QuickBooksEntityMapping.objects.filter(
            connection=self.connection,
            entity_type='customer',
            local_entity_id=str(transaction.customer.id),
            is_active=True
        ).first()

        if not customer_mapping:
            raise ValueError(f"Customer {transaction.customer.id} not synced to QuickBooks")

        qb_invoice = {
            'CustomerRef': {
                'value': customer_mapping.quickbooks_id
            },
            'TxnDate': transaction.created_at.strftime('%Y-%m-%d'),
            'DueDate': transaction.created_at.strftime('%Y-%m-%d'),
            'DocNumber': transaction.transaction_number,
        }

        # Add line items
        line_items = []

        # Main product/service line
        if transaction.product:
            product_mapping = QuickBooksEntityMapping.objects.filter(
                connection=self.connection,
                entity_type='product',
                local_entity_id=str(transaction.product.id),
                is_active=True
            ).first()

            if product_mapping:
                line_item = {
                    'DetailType': 'SalesItemLineDetail',
                    'Amount': float(transaction.subtotal),
                    'SalesItemLineDetail': {
                        'ItemRef': {
                            'value': product_mapping.quickbooks_id
                        },
                        'Qty': 1,
                        'UnitPrice': float(transaction.subtotal),
                    }
                }
                line_items.append(line_item)

        # Add discount line if applicable
        if transaction.discount_amount > 0:
            discount_account_id = self.connection.config.get('default_discount_account_id', '86')
            line_items.append({
                'DetailType': 'DiscountLineDetail',
                'Amount': float(transaction.discount_amount),
                'DiscountLineDetail': {
                    'DiscountAccountRef': {
                        'value': discount_account_id
                    },
                    'PercentBased': False,
                }
            })

        qb_invoice['Line'] = line_items

        # Add custom fields
        qb_invoice['CustomField'] = [
            {
                'DefinitionId': '1',
                'Name': 'ReAnalytics Transaction ID',
                'Type': 'StringType',
                'StringValue': str(transaction.id)
            }
        ]

        # Add notes
        if transaction.metadata:
            notes = f"Payment Method: {transaction.payment_method}\n"
            notes += f"Payment Gateway: {transaction.payment_gateway}\n"
            if transaction.gateway_transaction_id:
                notes += f"Gateway TX ID: {transaction.gateway_transaction_id}"
            qb_invoice['CustomerMemo'] = {
                'value': notes[:1000]  # QB limit
            }

        return self._clean_dict(qb_invoice)

    def map_payment_to_quickbooks(self, transaction: Transaction, invoice_id: str) -> Dict[str, Any]:
        """
        Map ReAnalytics Transaction payment to QuickBooks Payment.

        Args:
            transaction: Transaction instance
            invoice_id: QuickBooks Invoice ID to apply payment to

        Returns:
            QuickBooks Payment data dictionary
        """
        # Get customer mapping
        customer_mapping = QuickBooksEntityMapping.objects.filter(
            connection=self.connection,
            entity_type='customer',
            local_entity_id=str(transaction.customer.id),
            is_active=True
        ).first()

        if not customer_mapping:
            raise ValueError(f"Customer {transaction.customer.id} not synced to QuickBooks")

        # Get deposit account from config
        deposit_account_id = self.connection.config.get(
            'default_deposit_account_id',
            '35'  # Default: Undeposited Funds
        )

        qb_payment = {
            'CustomerRef': {
                'value': customer_mapping.quickbooks_id
            },
            'TotalAmt': float(transaction.total_amount),
            'TxnDate': transaction.completed_at.strftime('%Y-%m-%d') if transaction.completed_at else timezone.now().strftime('%Y-%m-%d'),
            'DepositToAccountRef': {
                'value': deposit_account_id
            },
        }

        # Link to invoice
        qb_payment['Line'] = [{
            'Amount': float(transaction.total_amount),
            'LinkedTxn': [{
                'TxnId': invoice_id,
                'TxnType': 'Invoice'
            }]
        }]

        # Add payment method
        payment_method_mapping = {
            'credit_card': 'Credit Card',
            'bank_transfer': 'Check',
            'paypal': 'Cash',
            'stripe': 'Credit Card',
        }

        payment_method_name = payment_method_mapping.get(
            transaction.payment_method.lower() if transaction.payment_method else '',
            'Cash'
        )

        # Payment method ref should be configured
        payment_method_id = self.connection.config.get(
            f'payment_method_{payment_method_name.lower().replace(" ", "_")}',
            '1'
        )

        qb_payment['PaymentMethodRef'] = {
            'value': payment_method_id
        }

        # Add reference number
        if transaction.gateway_transaction_id:
            qb_payment['PaymentRefNum'] = transaction.gateway_transaction_id[:21]  # QB limit

        return self._clean_dict(qb_payment)

    # ========== Utility Methods ==========

    def _clean_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Remove None values and empty strings from dictionary.

        Args:
            data: Dictionary to clean

        Returns:
            Cleaned dictionary
        """
        return {k: v for k, v in data.items() if v is not None and v != ''}

    def calculate_data_hash(self, data: Dict[str, Any]) -> str:
        """
        Calculate SHA256 hash of entity data for change detection.

        Args:
            data: Entity data dictionary

        Returns:
            Hex digest of SHA256 hash
        """
        # Sort keys for consistent hashing
        json_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()

    def get_or_create_mapping(
        self,
        entity_type: str,
        local_entity_id: str,
        quickbooks_id: str,
        quickbooks_type: str,
        sync_direction: str = 'bidirectional'
    ) -> QuickBooksEntityMapping:
        """
        Get or create entity mapping.

        Args:
            entity_type: Entity type (customer, product, etc.)
            local_entity_id: Local entity UUID
            quickbooks_id: QuickBooks entity ID
            quickbooks_type: QuickBooks entity type
            sync_direction: Sync direction

        Returns:
            QuickBooksEntityMapping instance
        """
        mapping, created = QuickBooksEntityMapping.objects.get_or_create(
            connection=self.connection,
            entity_type=entity_type,
            local_entity_id=str(local_entity_id),
            defaults={
                'quickbooks_id': quickbooks_id,
                'quickbooks_type': quickbooks_type,
                'local_entity_type': self._get_local_entity_type(entity_type),
                'sync_direction': sync_direction,
                'is_active': True,
            }
        )

        if not created and mapping.quickbooks_id != quickbooks_id:
            # Update QuickBooks ID if changed
            mapping.quickbooks_id = quickbooks_id
            mapping.save()

        return mapping

    def _get_local_entity_type(self, entity_type: str) -> str:
        """
        Get Django model name for entity type.

        Args:
            entity_type: Entity type

        Returns:
            Django model name (app.Model format)
        """
        mapping = {
            'customer': 'customers.Customer',
            'product': 'products.Product',
            'invoice': 'transactions.Transaction',
            'payment': 'transactions.Transaction',
        }
        return mapping.get(entity_type, '')

    def update_mapping_data(
        self,
        mapping: QuickBooksEntityMapping,
        local_data: Optional[Dict[str, Any]] = None,
        quickbooks_data: Optional[Dict[str, Any]] = None
    ):
        """
        Update mapping with latest data and hashes.

        Args:
            mapping: QuickBooksEntityMapping instance
            local_data: Local entity data
            quickbooks_data: QuickBooks entity data
        """
        if local_data:
            mapping.local_data_snapshot = local_data
            mapping.local_data_hash = self.calculate_data_hash(local_data)

        if quickbooks_data:
            mapping.quickbooks_data_snapshot = quickbooks_data
            mapping.quickbooks_data_hash = self.calculate_data_hash(quickbooks_data)
            # Update sync token if present
            if 'SyncToken' in quickbooks_data:
                mapping.quickbooks_sync_token = quickbooks_data['SyncToken']

        mapping.save()

    def detect_conflict(self, mapping: QuickBooksEntityMapping) -> bool:
        """
        Detect if entity has conflicting changes.

        Args:
            mapping: QuickBooksEntityMapping instance

        Returns:
            True if conflict detected
        """
        # Compare current hashes with stored hashes
        # This is a simplified version - full implementation would
        # fetch current data and compare

        if mapping.has_conflict:
            return True

        # Check if sync token changed (indicates QB was updated)
        # and local data was also updated since last sync
        # Implementation depends on specific business logic

        return False
