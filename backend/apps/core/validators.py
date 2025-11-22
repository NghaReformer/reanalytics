"""
Custom validators for ReAnalytics backend
Reusable validation functions for financial fields, percentages, and other common data types
"""

from decimal import Decimal, InvalidOperation
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from django.utils.translation import gettext_lazy as _
import re


def validate_percentage(value, min_value=0, max_value=100, decimal_places=2):
    """
    Validate percentage fields with configurable range and precision.

    Args:
        value: The percentage value to validate (as Decimal or float)
        min_value: Minimum allowed percentage (default: 0)
        max_value: Maximum allowed percentage (default: 100)
        decimal_places: Maximum allowed decimal places (default: 2)

    Raises:
        ValidationError: If value is outside range or has too many decimal places

    Usage:
        validators=[lambda v: validate_percentage(v, min=0, max=100)]
    """
    try:
        decimal_value = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(
            _('Invalid percentage value. Must be a valid number.'),
            code='invalid_percentage'
        )

    # Check range
    if decimal_value < Decimal(str(min_value)):
        raise ValidationError(
            _('Percentage must be at least %(min)s%%. Received: %(value)s%%') % {
                'min': min_value,
                'value': value
            },
            code='percentage_too_low'
        )

    if decimal_value > Decimal(str(max_value)):
        raise ValidationError(
            _('Percentage must not exceed %(max)s%%. Received: %(value)s%%') % {
                'max': max_value,
                'value': value
            },
            code='percentage_too_high'
        )

    # Check decimal places
    if decimal_places is not None:
        # Get the number of decimal places
        decimal_str = str(decimal_value)
        if '.' in decimal_str:
            actual_decimal_places = len(decimal_str.split('.')[1])
            if actual_decimal_places > decimal_places:
                raise ValidationError(
                    _('Percentage must have at most %(places)s decimal places. Received: %(value)s') % {
                        'places': decimal_places,
                        'value': value
                    },
                    code='too_many_decimal_places'
                )

    return decimal_value


def validate_currency_amount(value, min_amount=0, max_amount=1000000, decimal_places=2):
    """
    Validate monetary fields with configurable limits and precision.

    Args:
        value: The monetary amount to validate (as Decimal or float)
        min_amount: Minimum allowed amount (default: 0)
        max_amount: Maximum allowed amount (default: 1,000,000)
        decimal_places: Maximum allowed decimal places (default: 2)

    Raises:
        ValidationError: If value is outside range or has too many decimal places

    Usage:
        validators=[lambda v: validate_currency_amount(v, max_amount=10000)]
    """
    try:
        decimal_value = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(
            _('Invalid currency amount. Must be a valid number.'),
            code='invalid_currency'
        )

    # Check if negative (unless explicitly allowed)
    if min_amount >= 0 and decimal_value < 0:
        raise ValidationError(
            _('Amount must be positive. Received: $%(value)s') % {
                'value': value
            },
            code='negative_amount'
        )

    # Check minimum
    if decimal_value < Decimal(str(min_amount)):
        raise ValidationError(
            _('Amount must be at least $%(min)s. Received: $%(value)s') % {
                'min': min_amount,
                'value': value
            },
            code='amount_too_low'
        )

    # Check maximum
    if decimal_value > Decimal(str(max_amount)):
        raise ValidationError(
            _('Amount must not exceed $%(max)s. Received: $%(value)s') % {
                'max': f'{max_amount:,.2f}',
                'value': f'{value:,.2f}' if isinstance(value, (int, float, Decimal)) else value
            },
            code='amount_too_high'
        )

    # Check decimal places
    if decimal_places is not None:
        decimal_str = str(decimal_value)
        if '.' in decimal_str:
            actual_decimal_places = len(decimal_str.split('.')[1])
            if actual_decimal_places > decimal_places:
                raise ValidationError(
                    _('Amount must have at most %(places)s decimal places. Received: $%(value)s') % {
                        'places': decimal_places,
                        'value': value
                    },
                    code='too_many_decimal_places'
                )

    return decimal_value


def validate_positive_decimal(value, max_digits=10, decimal_places=2, allow_zero=True):
    """
    Generic validator for positive decimal fields.

    Args:
        value: The decimal value to validate
        max_digits: Maximum total digits allowed (default: 10)
        decimal_places: Maximum decimal places (default: 2)
        allow_zero: Whether to allow zero values (default: True)

    Raises:
        ValidationError: If value is invalid

    Usage:
        validators=[lambda v: validate_positive_decimal(v, max_digits=8, decimal_places=2)]
    """
    try:
        decimal_value = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(
            _('Invalid decimal value. Must be a valid number.'),
            code='invalid_decimal'
        )

    # Check if positive
    if decimal_value < 0:
        raise ValidationError(
            _('Value must be positive. Received: %(value)s') % {
                'value': value
            },
            code='negative_value'
        )

    # Check if zero is allowed
    if not allow_zero and decimal_value == 0:
        raise ValidationError(
            _('Value must be greater than zero.'),
            code='zero_not_allowed'
        )

    # Check total digits
    decimal_str = str(decimal_value).replace('.', '').replace('-', '')
    if len(decimal_str) > max_digits:
        raise ValidationError(
            _('Value must have at most %(max_digits)s total digits. Received: %(value)s') % {
                'max_digits': max_digits,
                'value': value
            },
            code='too_many_digits'
        )

    # Check decimal places
    if decimal_places is not None:
        decimal_str = str(decimal_value)
        if '.' in decimal_str:
            actual_decimal_places = len(decimal_str.split('.')[1])
            if actual_decimal_places > decimal_places:
                raise ValidationError(
                    _('Value must have at most %(places)s decimal places. Received: %(value)s') % {
                        'places': decimal_places,
                        'value': value
                    },
                    code='too_many_decimal_places'
                )

    return decimal_value


def validate_email_domain(value, allowed_domains=None, blocked_domains=None):
    """
    Validate email address with domain whitelist/blacklist.

    Args:
        value: Email address to validate
        allowed_domains: List of allowed domains (whitelist). If provided, only these domains are allowed.
        blocked_domains: List of blocked domains (blacklist). These domains are rejected.

    Raises:
        ValidationError: If email domain is not allowed or is blocked

    Usage:
        validators=[lambda v: validate_email_domain(v, allowed_domains=['company.com', 'partner.com'])]
    """
    # First validate basic email format
    email_validator = EmailValidator()
    email_validator(value)

    # Extract domain
    try:
        domain = value.split('@')[1].lower()
    except (IndexError, AttributeError):
        raise ValidationError(
            _('Invalid email format.'),
            code='invalid_email'
        )

    # Check whitelist
    if allowed_domains:
        allowed_domains_lower = [d.lower() for d in allowed_domains]
        if domain not in allowed_domains_lower:
            raise ValidationError(
                _('Email domain "%(domain)s" is not allowed. Allowed domains: %(allowed)s') % {
                    'domain': domain,
                    'allowed': ', '.join(allowed_domains)
                },
                code='domain_not_allowed'
            )

    # Check blacklist
    if blocked_domains:
        blocked_domains_lower = [d.lower() for d in blocked_domains]
        if domain in blocked_domains_lower:
            raise ValidationError(
                _('Email domain "%(domain)s" is not allowed.') % {
                    'domain': domain
                },
                code='domain_blocked'
            )

    return value


def validate_phone_number(value, country_code=None):
    """
    Validate phone number format.

    Args:
        value: Phone number to validate
        country_code: Optional country code for country-specific validation

    Raises:
        ValidationError: If phone number format is invalid

    Usage:
        validators=[validate_phone_number]
    """
    if not value:
        return value

    # Remove common separators
    cleaned = re.sub(r'[\s\-\(\)\.]', '', str(value))

    # Check if it contains only digits and optional + prefix
    if not re.match(r'^\+?\d{7,15}$', cleaned):
        raise ValidationError(
            _('Invalid phone number format. Must contain 7-15 digits and may start with +. Received: %(value)s') % {
                'value': value
            },
            code='invalid_phone'
        )

    # Country-specific validation (US example)
    if country_code == 'US':
        # US numbers should be 10 digits (without country code) or 11 with +1
        digits_only = cleaned.lstrip('+')
        if digits_only.startswith('1'):
            digits_only = digits_only[1:]

        if len(digits_only) != 10:
            raise ValidationError(
                _('US phone numbers must be 10 digits. Received: %(value)s') % {
                    'value': value
                },
                code='invalid_us_phone'
            )

    return value


def validate_commission_rates_total(rates_dict, max_total=100):
    """
    Validate that total commission rates don't exceed maximum.

    Args:
        rates_dict: Dictionary of commission rates by level (e.g., {1: 10.0, 2: 5.0, 3: 2.5})
        max_total: Maximum allowed total percentage (default: 100)

    Raises:
        ValidationError: If total rates exceed maximum

    Usage:
        rates = {1: obj.level_1_rate, 2: obj.level_2_rate}
        validate_commission_rates_total(rates)
    """
    try:
        total = sum(Decimal(str(rate)) for rate in rates_dict.values() if rate is not None)
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(
            _('Invalid commission rate values.'),
            code='invalid_rates'
        )

    if total > Decimal(str(max_total)):
        raise ValidationError(
            _('Total commission rates (%(total)s%%) cannot exceed %(max)s%%. Rates: %(rates)s') % {
                'total': total,
                'max': max_total,
                'rates': ', '.join([f'Level {k}: {v}%' for k, v in rates_dict.items() if v is not None])
            },
            code='rates_exceed_maximum'
        )

    return total


def validate_commission_amount_vs_transaction(commission_amount, transaction_amount):
    """
    Validate that commission amount doesn't exceed transaction amount.

    Args:
        commission_amount: The commission amount
        transaction_amount: The transaction amount

    Raises:
        ValidationError: If commission exceeds transaction
    """
    try:
        commission = Decimal(str(commission_amount))
        transaction = Decimal(str(transaction_amount))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(
            _('Invalid amount values.'),
            code='invalid_amounts'
        )

    if commission > transaction:
        raise ValidationError(
            _('Commission amount ($%(commission)s) cannot exceed transaction amount ($%(transaction)s).') % {
                'commission': commission,
                'transaction': transaction
            },
            code='commission_exceeds_transaction'
        )

    return commission


def validate_date_range(start_date, end_date, allow_equal=True):
    """
    Validate that end_date is after start_date.

    Args:
        start_date: The start date
        end_date: The end date
        allow_equal: Whether to allow equal dates (default: True)

    Raises:
        ValidationError: If date range is invalid
    """
    if not start_date or not end_date:
        return

    if allow_equal:
        if end_date < start_date:
            raise ValidationError(
                _('End date must be on or after start date.'),
                code='invalid_date_range'
            )
    else:
        if end_date <= start_date:
            raise ValidationError(
                _('End date must be after start date.'),
                code='invalid_date_range'
            )


def validate_json_schema(value, required_keys=None, optional_keys=None):
    """
    Validate JSON field structure.

    Args:
        value: The JSON value (dict)
        required_keys: Set of required keys
        optional_keys: Set of optional keys

    Raises:
        ValidationError: If JSON structure is invalid
    """
    if not isinstance(value, dict):
        raise ValidationError(
            _('Value must be a valid JSON object.'),
            code='invalid_json'
        )

    if required_keys:
        missing_keys = set(required_keys) - set(value.keys())
        if missing_keys:
            raise ValidationError(
                _('Missing required keys: %(keys)s') % {
                    'keys': ', '.join(missing_keys)
                },
                code='missing_required_keys'
            )

    if optional_keys is not None:
        # If optional_keys is provided, only allow required + optional keys
        allowed_keys = set(required_keys or []) | set(optional_keys)
        extra_keys = set(value.keys()) - allowed_keys
        if extra_keys:
            raise ValidationError(
                _('Unexpected keys: %(keys)s') % {
                    'keys': ', '.join(extra_keys)
                },
                code='unexpected_keys'
            )

    return value
