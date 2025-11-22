"""
Tests for custom validators
Comprehensive test suite for financial validation logic
"""

from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from apps.core.validators import (
    validate_percentage,
    validate_currency_amount,
    validate_positive_decimal,
    validate_email_domain,
    validate_phone_number,
    validate_commission_rates_total,
    validate_commission_amount_vs_transaction,
    validate_date_range,
    validate_json_schema
)
from datetime import datetime, timedelta


class PercentageValidatorTestCase(TestCase):
    """Test validate_percentage function"""

    def test_valid_percentage(self):
        """Test valid percentage values"""
        # Should not raise any exception
        validate_percentage(50.0)
        validate_percentage(0.0)
        validate_percentage(100.0)
        validate_percentage(Decimal('25.5'))

    def test_negative_percentage(self):
        """Test negative percentage raises error"""
        with self.assertRaises(ValidationError) as context:
            validate_percentage(-10.0)
        self.assertIn('at least 0%', str(context.exception))

    def test_percentage_exceeds_100(self):
        """Test percentage > 100 raises error"""
        with self.assertRaises(ValidationError) as context:
            validate_percentage(150.0)
        self.assertIn('not exceed 100%', str(context.exception))

    def test_too_many_decimal_places(self):
        """Test percentage with too many decimal places"""
        with self.assertRaises(ValidationError) as context:
            validate_percentage(Decimal('10.12345'), decimal_places=2)
        self.assertIn('at most 2 decimal places', str(context.exception))

    def test_custom_range(self):
        """Test custom min/max range"""
        validate_percentage(50.0, min_value=25, max_value=75)

        with self.assertRaises(ValidationError):
            validate_percentage(20.0, min_value=25, max_value=75)

        with self.assertRaises(ValidationError):
            validate_percentage(80.0, min_value=25, max_value=75)


class CurrencyAmountValidatorTestCase(TestCase):
    """Test validate_currency_amount function"""

    def test_valid_amount(self):
        """Test valid currency amounts"""
        validate_currency_amount(100.50)
        validate_currency_amount(Decimal('999999.99'))
        validate_currency_amount(0.01)

    def test_negative_amount(self):
        """Test negative amount raises error"""
        with self.assertRaises(ValidationError) as context:
            validate_currency_amount(-500.00)
        self.assertIn('must be positive', str(context.exception))

    def test_amount_exceeds_maximum(self):
        """Test amount exceeding limit"""
        with self.assertRaises(ValidationError) as context:
            validate_currency_amount(2000000.00, max_amount=1000000)
        self.assertIn('not exceed', str(context.exception))

    def test_too_many_decimal_places(self):
        """Test amount with too many decimal places"""
        with self.assertRaises(ValidationError) as context:
            validate_currency_amount(Decimal('100.999'), decimal_places=2)
        self.assertIn('at most 2 decimal places', str(context.exception))

    def test_zero_amount(self):
        """Test zero amount is allowed by default"""
        validate_currency_amount(0.00)


class PositiveDecimalValidatorTestCase(TestCase):
    """Test validate_positive_decimal function"""

    def test_valid_decimal(self):
        """Test valid positive decimals"""
        validate_positive_decimal(100.50)
        validate_positive_decimal(Decimal('999.99'))

    def test_negative_decimal(self):
        """Test negative decimal raises error"""
        with self.assertRaises(ValidationError) as context:
            validate_positive_decimal(-50.0)
        self.assertIn('must be positive', str(context.exception))

    def test_zero_allowed(self):
        """Test zero is allowed by default"""
        validate_positive_decimal(0.0, allow_zero=True)

    def test_zero_not_allowed(self):
        """Test zero can be disallowed"""
        with self.assertRaises(ValidationError) as context:
            validate_positive_decimal(0.0, allow_zero=False)
        self.assertIn('greater than zero', str(context.exception))


class EmailDomainValidatorTestCase(TestCase):
    """Test validate_email_domain function"""

    def test_valid_email(self):
        """Test valid email passes"""
        validate_email_domain('user@example.com')

    def test_allowed_domains(self):
        """Test domain whitelist"""
        validate_email_domain('user@company.com', allowed_domains=['company.com', 'partner.com'])

        with self.assertRaises(ValidationError) as context:
            validate_email_domain('user@other.com', allowed_domains=['company.com', 'partner.com'])
        self.assertIn('not allowed', str(context.exception))

    def test_blocked_domains(self):
        """Test domain blacklist"""
        with self.assertRaises(ValidationError) as context:
            validate_email_domain('user@spam.com', blocked_domains=['spam.com', 'fake.com'])
        self.assertIn('not allowed', str(context.exception))


class PhoneNumberValidatorTestCase(TestCase):
    """Test validate_phone_number function"""

    def test_valid_phone(self):
        """Test valid phone numbers"""
        validate_phone_number('+1234567890')
        validate_phone_number('123-456-7890')
        validate_phone_number('(123) 456-7890')

    def test_invalid_phone(self):
        """Test invalid phone numbers"""
        with self.assertRaises(ValidationError):
            validate_phone_number('123')  # Too short

        with self.assertRaises(ValidationError):
            validate_phone_number('abc-def-ghij')  # Letters


class CommissionRatesTotalValidatorTestCase(TestCase):
    """Test validate_commission_rates_total function"""

    def test_valid_total(self):
        """Test valid commission rate totals"""
        rates = {1: 10.0, 2: 5.0, 3: 2.5}
        total = validate_commission_rates_total(rates, max_total=100)
        self.assertEqual(total, Decimal('17.5'))

    def test_exceeds_maximum(self):
        """Test rates exceeding maximum"""
        rates = {1: 50.0, 2: 40.0, 3: 20.0}
        with self.assertRaises(ValidationError) as context:
            validate_commission_rates_total(rates, max_total=100)
        self.assertIn('cannot exceed 100%', str(context.exception))

    def test_handles_none_values(self):
        """Test handling of None values"""
        rates = {1: 10.0, 2: None, 3: 5.0}
        total = validate_commission_rates_total(rates)
        self.assertEqual(total, Decimal('15.0'))


class CommissionAmountVsTransactionValidatorTestCase(TestCase):
    """Test validate_commission_amount_vs_transaction function"""

    def test_valid_commission(self):
        """Test commission less than transaction"""
        validate_commission_amount_vs_transaction(50.0, 100.0)

    def test_commission_exceeds_transaction(self):
        """Test commission exceeding transaction"""
        with self.assertRaises(ValidationError) as context:
            validate_commission_amount_vs_transaction(150.0, 100.0)
        self.assertIn('cannot exceed transaction amount', str(context.exception))


class DateRangeValidatorTestCase(TestCase):
    """Test validate_date_range function"""

    def test_valid_date_range(self):
        """Test valid date ranges"""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 12, 31)
        validate_date_range(start, end)

    def test_invalid_date_range(self):
        """Test invalid date range"""
        start = datetime(2024, 12, 31)
        end = datetime(2024, 1, 1)
        with self.assertRaises(ValidationError) as context:
            validate_date_range(start, end)
        self.assertIn('after start date', str(context.exception))

    def test_equal_dates_allowed(self):
        """Test equal dates are allowed by default"""
        date = datetime(2024, 1, 1)
        validate_date_range(date, date, allow_equal=True)

    def test_equal_dates_not_allowed(self):
        """Test equal dates can be disallowed"""
        date = datetime(2024, 1, 1)
        with self.assertRaises(ValidationError):
            validate_date_range(date, date, allow_equal=False)


class JSONSchemaValidatorTestCase(TestCase):
    """Test validate_json_schema function"""

    def test_valid_json(self):
        """Test valid JSON structure"""
        data = {'name': 'John', 'age': 30}
        validate_json_schema(data, required_keys=['name', 'age'])

    def test_missing_required_keys(self):
        """Test missing required keys"""
        data = {'name': 'John'}
        with self.assertRaises(ValidationError) as context:
            validate_json_schema(data, required_keys=['name', 'age'])
        self.assertIn('Missing required keys', str(context.exception))

    def test_unexpected_keys(self):
        """Test unexpected keys"""
        data = {'name': 'John', 'age': 30, 'extra': 'value'}
        with self.assertRaises(ValidationError) as context:
            validate_json_schema(data, required_keys=['name'], optional_keys=['age'])
        self.assertIn('Unexpected keys', str(context.exception))

    def test_not_dict(self):
        """Test non-dict value"""
        with self.assertRaises(ValidationError) as context:
            validate_json_schema(['not', 'a', 'dict'])
        self.assertIn('must be a valid JSON object', str(context.exception))
