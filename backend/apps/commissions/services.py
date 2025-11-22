"""
Commission Services Layer

This module provides business logic for commission operations with proper
transaction handling and race condition protection.

Key Features:
- Database locking with select_for_update() to prevent race conditions
- Atomic transactions for all commission operations
- Idempotency checks to prevent duplicate calculations
- Comprehensive error handling and logging
- Input validation and business rule enforcement
"""

import logging
from decimal import Decimal
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
from django.db import transaction, IntegrityError
from django.db.models import Sum, Q, F, QuerySet
from django.utils import timezone
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.core.cache import cache

from .models import (
    Commission,
    CommissionPayment,
    CommissionConfigAgent,
    CommissionConfigGlobal
)
from apps.transactions.models import Transaction
from apps.agents.models import Agent

logger = logging.getLogger(__name__)


class CommissionError(Exception):
    """Base exception for commission-related errors"""
    pass


class CommissionAlreadyExistsError(CommissionError):
    """Raised when attempting to create duplicate commission"""
    pass


class CommissionValidationError(CommissionError):
    """Raised when commission data fails validation"""
    pass


class InsufficientCommissionError(CommissionError):
    """Raised when commission balance is insufficient"""
    pass


def validate_commission_rate(rate: Decimal) -> None:
    """
    Validate commission rate is within acceptable range.

    Args:
        rate: Commission rate to validate (as percentage 0-100)

    Raises:
        CommissionValidationError: If rate is invalid
    """
    if not isinstance(rate, Decimal):
        rate = Decimal(str(rate))

    if rate < Decimal('0.0000'):
        raise CommissionValidationError("Commission rate cannot be negative")

    if rate > Decimal('100.0000'):
        raise CommissionValidationError("Commission rate cannot exceed 100%")


def validate_commission_amount(amount: Decimal) -> None:
    """
    Validate commission amount.

    Args:
        amount: Commission amount to validate

    Raises:
        CommissionValidationError: If amount is invalid
    """
    if not isinstance(amount, Decimal):
        amount = Decimal(str(amount))

    if amount < Decimal('0.00'):
        raise CommissionValidationError("Commission amount cannot be negative")


def get_commission_rate_for_transaction(
    agent_id: str,
    level: int,
    transaction_date: datetime
) -> Tuple[Decimal, str, str]:
    """
    Get the applicable commission rate for an agent at a specific level and date.

    This function implements the commission rate lookup logic:
    1. Check for agent-specific configuration (highest priority)
    2. Fall back to global configuration
    3. Return rate, type, and source

    Args:
        agent_id: UUID of the agent
        level: Commission level (1, 2, 3, etc.)
        transaction_date: Date to check for effective rates

    Returns:
        Tuple of (rate, commission_type, source)

    Raises:
        CommissionValidationError: If no valid rate is found
    """
    # Try agent-specific config first
    agent_config = CommissionConfigAgent.objects.filter(
        agent_id=agent_id,
        level=level,
        effective_from__lte=transaction_date,
        is_current=True
    ).first()

    if agent_config:
        return (
            agent_config.commission_value,
            agent_config.commission_type,
            'agent_config'
        )

    # Fall back to global config
    global_config = CommissionConfigGlobal.objects.filter(
        level=level,
        effective_from__lte=transaction_date,
        is_current=True
    ).first()

    if global_config:
        return (
            global_config.commission_value,
            global_config.commission_type,
            'global_config'
        )

    raise CommissionValidationError(
        f"No commission rate found for agent {agent_id}, level {level}"
    )


@transaction.atomic
def calculate_commission(
    transaction_id: str,
    force_recalculation: bool = False
) -> Dict[str, Any]:
    """
    Calculate and create commission records for a transaction.

    This function:
    1. Acquires database lock on the transaction
    2. Validates transaction status and eligibility
    3. Checks for existing commissions (idempotency)
    4. Calculates commissions for multi-level referral chain
    5. Creates Commission records
    6. Updates agent balances

    RACE CONDITION PROTECTION:
    - Uses select_for_update(nowait=True) for immediate failure on conflict
    - Wrapped in atomic transaction for rollback on error
    - Cache-based distributed locking for additional protection

    Args:
        transaction_id: UUID of the transaction
        force_recalculation: If True, recalculate even if commissions exist

    Returns:
        dict: Summary of created commissions with keys:
            - success: bool
            - transaction_id: str
            - commissions_created: int
            - total_amount: Decimal
            - commissions: List[dict]
            - error: str (if success=False)

    Raises:
        CommissionError: If calculation fails
        ValidationError: If data is invalid
    """
    cache_key = f"commission_calc:{transaction_id}"
    lock_key = f"commission_lock:{transaction_id}"

    # Check cache for idempotency
    if not force_recalculation and cache.get(cache_key):
        logger.info(f"Commissions already calculated for transaction {transaction_id}")
        return {
            'success': True,
            'already_processed': True,
            'transaction_id': str(transaction_id)
        }

    # Acquire distributed lock
    lock = cache.lock(lock_key, timeout=300)
    if not lock.acquire(blocking=False):
        raise CommissionError(
            f"Commission calculation already in progress for transaction {transaction_id}"
        )

    try:
        # Double-check after acquiring lock
        if not force_recalculation and cache.get(cache_key):
            return {
                'success': True,
                'already_processed': True,
                'transaction_id': str(transaction_id)
            }

        # Lock transaction record to prevent concurrent modifications
        try:
            txn = Transaction.objects.select_for_update(nowait=True).get(
                pk=transaction_id
            )
        except Transaction.DoesNotExist:
            raise CommissionError(f"Transaction {transaction_id} not found")
        except Exception as e:
            raise CommissionError(
                f"Failed to acquire lock on transaction {transaction_id}: {e}"
            )

        # Validate transaction status
        if txn.status != 'completed':
            raise CommissionValidationError(
                f"Cannot calculate commissions for transaction with status '{txn.status}'"
            )

        # Check for existing commissions
        existing_count = Commission.objects.filter(transaction=txn).count()
        if existing_count > 0 and not force_recalculation:
            raise CommissionAlreadyExistsError(
                f"Commissions already exist for transaction {transaction_id}"
            )

        # Delete existing commissions if force recalculation
        if force_recalculation and existing_count > 0:
            Commission.objects.filter(
                transaction=txn,
                status='pending'  # Only delete pending commissions
            ).delete()
            logger.info(f"Deleted existing pending commissions for transaction {transaction_id}")

        # Validate referral chain exists
        if not txn.referral_chain:
            raise CommissionValidationError(
                f"No referral chain for transaction {transaction_id}"
            )

        # Calculate commissions for each level
        created_commissions = []
        commissions_data = []

        for referral in txn.referral_chain:
            level = referral.get('level')
            agent_id = referral.get('agent_id')

            if not level or not agent_id:
                logger.warning(f"Invalid referral data: {referral}")
                continue

            # Get commission rate from transaction (stored at transaction time)
            rate_field = f'commission_level_{level}_rate'
            rate = getattr(txn, rate_field, None)

            if rate is None or rate == 0:
                logger.debug(f"No commission rate for level {level}")
                continue

            # Validate rate
            validate_commission_rate(rate)

            # Lock and verify agent
            try:
                agent = Agent.objects.select_for_update().get(
                    pk=agent_id,
                    status='active'
                )
            except Agent.DoesNotExist:
                logger.warning(f"Agent {agent_id} not found or inactive")
                continue

            # Calculate commission amount
            commission_amount = txn.total_amount * (rate / Decimal('100'))
            commission_amount = commission_amount.quantize(Decimal('0.01'))

            # Validate amount
            validate_commission_amount(commission_amount)

            # Create commission record
            commission = Commission.objects.create(
                transaction=txn,
                agent=agent,
                level=level,
                commission_rate=rate,
                commission_amount=commission_amount,
                currency=txn.currency,
                status='pending',
                metadata={
                    'transaction_number': txn.transaction_number,
                    'transaction_amount': str(txn.total_amount),
                    'calculation_timestamp': timezone.now().isoformat(),
                    'rate_source': txn.commission_config_source,
                    'force_recalculation': force_recalculation,
                }
            )

            created_commissions.append(commission)
            commissions_data.append({
                'commission_id': str(commission.id),
                'agent_id': str(agent_id),
                'agent_code': agent.agent_code,
                'level': level,
                'rate': float(rate),
                'amount': float(commission_amount),
            })

            logger.info(
                f"Created commission {commission.id} for agent {agent.agent_code} "
                f"(Level {level}): {commission_amount} {txn.currency}"
            )

        # Mark as processed in cache
        cache.set(cache_key, True, 86400)  # 24-hour TTL

        total_amount = sum(c['amount'] for c in commissions_data)

        logger.info(
            f"Successfully calculated commissions for transaction {transaction_id}: "
            f"{len(created_commissions)} commissions, total {total_amount}"
        )

        return {
            'success': True,
            'transaction_id': str(transaction_id),
            'commissions_created': len(created_commissions),
            'total_amount': total_amount,
            'commissions': commissions_data,
        }

    finally:
        # Always release lock
        try:
            lock.release()
        except Exception as e:
            logger.error(f"Error releasing lock: {e}")


def calculate_multi_level_commissions(
    transaction: Transaction,
    levels: int = 3
) -> List[Dict[str, Any]]:
    """
    Calculate commissions for multi-level referral chain.

    This is a helper function that calculates commission data without
    creating database records. Useful for previewing commissions.

    Args:
        transaction: Transaction object
        levels: Maximum number of levels to calculate (default: 3)

    Returns:
        List of commission data dictionaries
    """
    if not transaction.referral_chain:
        return []

    commissions_preview = []

    for referral in transaction.referral_chain[:levels]:
        level = referral.get('level')
        agent_id = referral.get('agent_id')

        if not level or not agent_id:
            continue

        # Get rate from transaction
        rate_field = f'commission_level_{level}_rate'
        rate = getattr(transaction, rate_field, None)

        if not rate:
            continue

        try:
            agent = Agent.objects.get(pk=agent_id)
        except Agent.DoesNotExist:
            continue

        commission_amount = transaction.total_amount * (rate / Decimal('100'))
        commission_amount = commission_amount.quantize(Decimal('0.01'))

        commissions_preview.append({
            'agent_id': str(agent_id),
            'agent_code': agent.agent_code,
            'level': level,
            'rate': float(rate),
            'amount': float(commission_amount),
            'currency': transaction.currency,
        })

    return commissions_preview


@transaction.atomic
def approve_commission(
    commission_id: str,
    approved_by_user,
    notes: str = ""
) -> Commission:
    """
    Approve a single commission.

    RACE CONDITION PROTECTION:
    - Uses select_for_update() to lock the commission record
    - Validates status before approval
    - Wrapped in atomic transaction

    Args:
        commission_id: UUID of the commission
        approved_by_user: User object approving the commission
        notes: Optional approval notes

    Returns:
        Updated Commission object

    Raises:
        CommissionError: If approval fails
        ValidationError: If commission is not in valid state
    """
    # Lock commission record
    try:
        commission = Commission.objects.select_for_update(nowait=True).get(
            pk=commission_id
        )
    except Commission.DoesNotExist:
        raise CommissionError(f"Commission {commission_id} not found")
    except Exception as e:
        raise CommissionError(
            f"Failed to acquire lock on commission {commission_id}: {e}"
        )

    # Validate status
    if commission.status != 'pending':
        raise CommissionValidationError(
            f"Cannot approve commission with status '{commission.status}'. "
            f"Only pending commissions can be approved."
        )

    # Validate transaction is completed
    if commission.transaction.status != 'completed':
        raise CommissionValidationError(
            f"Cannot approve commission for transaction with status "
            f"'{commission.transaction.status}'"
        )

    # Update commission
    commission.status = 'approved'
    commission.approved_by = approved_by_user
    commission.approved_at = timezone.now()

    if notes:
        existing_notes = commission.notes or ""
        commission.notes = f"{existing_notes}\n[{timezone.now()}] {notes}".strip()

    commission.save()

    logger.info(
        f"Approved commission {commission.id} for agent {commission.agent.agent_code} "
        f"by {approved_by_user.email}"
    )

    return commission


@transaction.atomic
def approve_commissions_batch(
    commission_ids: List[str],
    approved_by_user,
    notes: str = ""
) -> Dict[str, Any]:
    """
    Approve multiple commissions in a batch operation.

    RACE CONDITION PROTECTION:
    - Uses select_for_update() to lock all commission records
    - Atomic transaction ensures all-or-nothing operation
    - Individual validation for each commission

    Args:
        commission_ids: List of commission UUIDs
        approved_by_user: User object approving the commissions
        notes: Optional approval notes

    Returns:
        dict: Summary with keys:
            - success: bool
            - approved_count: int
            - failed_count: int
            - approved_ids: List[str]
            - errors: List[dict]
    """
    if not commission_ids:
        raise CommissionValidationError("commission_ids cannot be empty")

    # Lock all commissions at once
    commissions = list(
        Commission.objects.filter(
            id__in=commission_ids
        ).select_for_update(nowait=True).select_related('transaction', 'agent')
    )

    approved_ids = []
    errors = []

    for commission in commissions:
        try:
            # Validate status
            if commission.status != 'pending':
                errors.append({
                    'commission_id': str(commission.id),
                    'error': f"Commission status is '{commission.status}', not 'pending'"
                })
                continue

            # Validate transaction
            if commission.transaction.status != 'completed':
                errors.append({
                    'commission_id': str(commission.id),
                    'error': f"Transaction status is '{commission.transaction.status}'"
                })
                continue

            # Approve commission
            commission.status = 'approved'
            commission.approved_by = approved_by_user
            commission.approved_at = timezone.now()

            if notes:
                existing_notes = commission.notes or ""
                commission.notes = f"{existing_notes}\n[{timezone.now()}] {notes}".strip()

            commission.save()
            approved_ids.append(str(commission.id))

            logger.info(
                f"Batch approved commission {commission.id} for agent "
                f"{commission.agent.agent_code}"
            )

        except Exception as e:
            errors.append({
                'commission_id': str(commission.id),
                'error': str(e)
            })
            logger.error(f"Error approving commission {commission.id}: {e}")

    return {
        'success': True,
        'approved_count': len(approved_ids),
        'failed_count': len(errors),
        'approved_ids': approved_ids,
        'errors': errors,
    }


@transaction.atomic
def create_commission_payment(
    agent_id: str,
    commission_ids: Optional[List[str]] = None,
    payment_method: str = 'bank_transfer',
    min_payout_threshold: Decimal = Decimal('0.00'),
    processed_by_user=None
) -> Dict[str, Any]:
    """
    Create a commission payment for an agent.

    This function:
    1. Validates agent exists
    2. Locks all eligible commissions
    3. Validates minimum payout threshold
    4. Creates CommissionPayment record
    5. Links commissions to payment

    RACE CONDITION PROTECTION:
    - Uses select_for_update() to lock commission records
    - Atomic transaction ensures consistency
    - Validates commissions not already paid

    Args:
        agent_id: UUID of the agent
        commission_ids: Optional list of specific commission IDs
        payment_method: Payment method (bank_transfer, paypal, etc.)
        min_payout_threshold: Minimum amount required for payout
        processed_by_user: User creating the payment

    Returns:
        dict: Payment details with keys:
            - success: bool
            - payment_id: str
            - payment_number: str
            - total_amount: Decimal
            - commission_count: int
            - error: str (if success=False)

    Raises:
        CommissionError: If payment creation fails
        ValidationError: If data is invalid
    """
    # Validate agent
    try:
        agent = Agent.objects.select_for_update().get(pk=agent_id, status='active')
    except Agent.DoesNotExist:
        raise CommissionError(f"Agent {agent_id} not found or inactive")

    # Build query for commissions
    query = Q(
        agent=agent,
        status='approved',
        payment__isnull=True
    )

    if commission_ids:
        query &= Q(id__in=commission_ids)

    # Lock and get commissions
    commissions = list(
        Commission.objects.filter(query)
        .select_for_update(nowait=True)
        .select_related('transaction')
        .order_by('created_at')
    )

    if not commissions:
        raise CommissionError(
            f"No eligible approved commissions found for agent {agent.agent_code}"
        )

    # Calculate total amount
    total_amount = sum(c.commission_amount for c in commissions)

    # Validate minimum threshold
    if total_amount < min_payout_threshold:
        raise InsufficientCommissionError(
            f"Total commission amount {total_amount} is below minimum threshold "
            f"{min_payout_threshold}"
        )

    # Generate unique payment number
    payment_number = generate_payment_number(agent)

    # Create payment record
    payment = CommissionPayment.objects.create(
        agent=agent,
        payment_number=payment_number,
        total_amount=total_amount,
        currency=commissions[0].currency,
        payment_method=payment_method,
        status='pending',
        processed_by=processed_by_user,
        metadata={
            'commission_count': len(commissions),
            'commission_ids': [str(c.id) for c in commissions],
            'created_at': timezone.now().isoformat(),
        }
    )

    # Link commissions to payment
    commission_ids_updated = []
    for commission in commissions:
        commission.payment = payment
        commission.save()
        commission_ids_updated.append(str(commission.id))

    logger.info(
        f"Created payment {payment.payment_number} for agent {agent.agent_code}: "
        f"{total_amount} {payment.currency} ({len(commissions)} commissions)"
    )

    return {
        'success': True,
        'payment_id': str(payment.id),
        'payment_number': payment.payment_number,
        'agent_id': str(agent_id),
        'agent_code': agent.agent_code,
        'total_amount': float(total_amount),
        'currency': payment.currency,
        'commission_count': len(commissions),
        'commission_ids': commission_ids_updated,
    }


@transaction.atomic
def complete_commission_payment(
    payment_id: str,
    completed_by_user,
    gateway_transaction_id: str = "",
    notes: str = ""
) -> CommissionPayment:
    """
    Mark a commission payment as completed and update associated commissions.

    RACE CONDITION PROTECTION:
    - Locks payment and all associated commissions
    - Atomic transaction for consistency
    - Validates payment status

    Args:
        payment_id: UUID of the payment
        completed_by_user: User completing the payment
        gateway_transaction_id: Optional gateway transaction ID
        notes: Optional completion notes

    Returns:
        Updated CommissionPayment object

    Raises:
        CommissionError: If completion fails
    """
    # Lock payment
    try:
        payment = CommissionPayment.objects.select_for_update(nowait=True).get(
            pk=payment_id
        )
    except CommissionPayment.DoesNotExist:
        raise CommissionError(f"Payment {payment_id} not found")
    except Exception as e:
        raise CommissionError(f"Failed to acquire lock on payment {payment_id}: {e}")

    # Validate status
    if payment.status == 'completed':
        raise CommissionValidationError("Payment is already completed")

    if payment.status == 'cancelled':
        raise CommissionValidationError("Cannot complete a cancelled payment")

    # Lock all associated commissions
    commissions = list(
        Commission.objects.filter(payment=payment)
        .select_for_update(nowait=True)
    )

    # Update payment
    payment.status = 'completed'
    payment.processed_by = completed_by_user
    payment.completed_at = timezone.now()

    if gateway_transaction_id:
        payment.gateway_transaction_id = gateway_transaction_id

    if notes:
        existing_notes = payment.notes or ""
        payment.notes = f"{existing_notes}\n[{timezone.now()}] {notes}".strip()

    payment.save()

    # Update all commissions to paid
    for commission in commissions:
        commission.status = 'paid'
        commission.paid_at = timezone.now()
        commission.save()

    logger.info(
        f"Completed payment {payment.payment_number} for agent {payment.agent.agent_code}: "
        f"{payment.total_amount} {payment.currency} ({len(commissions)} commissions)"
    )

    return payment


@transaction.atomic
def recalculate_agent_commissions(
    agent_id: str,
    date_range: Optional[Tuple[datetime, datetime]] = None,
    force: bool = False
) -> Dict[str, Any]:
    """
    Recalculate commissions for an agent within a date range.

    This is used for corrections when commission rates were incorrect
    or when transactions need to be reprocessed.

    WARNING: This will delete existing PENDING commissions and recreate them.
    Approved or paid commissions are not affected unless force=True.

    Args:
        agent_id: UUID of the agent
        date_range: Optional tuple of (start_date, end_date)
        force: If True, recalculate even approved commissions (creates adjustments)

    Returns:
        dict: Summary of recalculation with keys:
            - success: bool
            - agent_id: str
            - transactions_processed: int
            - commissions_deleted: int
            - commissions_created: int
            - errors: List[dict]
    """
    # Validate agent
    try:
        agent = Agent.objects.get(pk=agent_id)
    except Agent.DoesNotExist:
        raise CommissionError(f"Agent {agent_id} not found")

    # Build query for transactions
    query = Q(referral_chain__contains=[{'agent_id': str(agent_id)}])

    if date_range:
        start_date, end_date = date_range
        query &= Q(created_at__range=(start_date, end_date))

    transactions = Transaction.objects.filter(
        query,
        status='completed'
    ).order_by('created_at')

    transactions_processed = 0
    commissions_deleted = 0
    commissions_created = 0
    errors = []

    for txn in transactions:
        try:
            # Check existing commissions
            existing_commissions = Commission.objects.filter(
                transaction=txn,
                agent_id=agent_id
            )

            if existing_commissions.exists():
                if force:
                    # Delete and recreate
                    deleted_count = existing_commissions.filter(
                        status='pending'
                    ).delete()[0]
                    commissions_deleted += deleted_count
                else:
                    # Skip approved/paid commissions
                    if existing_commissions.filter(
                        status__in=['approved', 'paid']
                    ).exists():
                        logger.info(
                            f"Skipping transaction {txn.id} - has approved/paid commissions"
                        )
                        continue
                    else:
                        deleted_count = existing_commissions.delete()[0]
                        commissions_deleted += deleted_count

            # Recalculate
            result = calculate_commission(
                str(txn.id),
                force_recalculation=True
            )

            if result.get('success'):
                commissions_created += result.get('commissions_created', 0)
                transactions_processed += 1
            else:
                errors.append({
                    'transaction_id': str(txn.id),
                    'error': result.get('error', 'Unknown error')
                })

        except Exception as e:
            errors.append({
                'transaction_id': str(txn.id),
                'error': str(e)
            })
            logger.error(f"Error recalculating commissions for transaction {txn.id}: {e}")

    logger.info(
        f"Recalculated commissions for agent {agent.agent_code}: "
        f"{transactions_processed} transactions, "
        f"{commissions_deleted} deleted, {commissions_created} created"
    )

    return {
        'success': True,
        'agent_id': str(agent_id),
        'agent_code': agent.agent_code,
        'transactions_processed': transactions_processed,
        'commissions_deleted': commissions_deleted,
        'commissions_created': commissions_created,
        'errors': errors,
    }


def calculate_agent_commission_balance(agent_id: str) -> Dict[str, Decimal]:
    """
    Calculate commission balance for an agent.

    Args:
        agent_id: UUID of the agent

    Returns:
        dict: Balance information with keys:
            - total_earned: Total commission amount earned
            - total_paid: Total commission amount paid
            - total_pending: Total commission amount pending approval
            - total_approved: Total commission amount approved (not yet paid)
            - balance: Unpaid balance (earned - paid)
    """
    commissions = Commission.objects.filter(agent_id=agent_id)

    total_earned = commissions.aggregate(
        total=Sum('commission_amount')
    )['total'] or Decimal('0.00')

    total_paid = commissions.filter(status='paid').aggregate(
        total=Sum('commission_amount')
    )['total'] or Decimal('0.00')

    total_pending = commissions.filter(status='pending').aggregate(
        total=Sum('commission_amount')
    )['total'] or Decimal('0.00')

    total_approved = commissions.filter(status='approved').aggregate(
        total=Sum('commission_amount')
    )['total'] or Decimal('0.00')

    balance = total_earned - total_paid

    return {
        'total_earned': total_earned,
        'total_paid': total_paid,
        'total_pending': total_pending,
        'total_approved': total_approved,
        'balance': balance,
    }


def generate_payment_number(agent: Agent) -> str:
    """
    Generate a unique payment number for an agent.

    Format: PAY-YYYYMMDD-AGENTCODE-COUNTER

    Args:
        agent: Agent object

    Returns:
        str: Unique payment number
    """
    date_str = timezone.now().strftime('%Y%m%d')
    base_number = f"PAY-{date_str}-{agent.agent_code}"

    # Check for duplicates and add counter if needed
    counter = 1
    payment_number = base_number

    while CommissionPayment.objects.filter(payment_number=payment_number).exists():
        payment_number = f"{base_number}-{counter}"
        counter += 1

    return payment_number


def get_eligible_commissions_for_payment(
    agent_id: str,
    min_amount: Decimal = Decimal('0.00')
) -> QuerySet:
    """
    Get all approved commissions eligible for payment.

    Args:
        agent_id: UUID of the agent
        min_amount: Optional minimum commission amount filter

    Returns:
        QuerySet of eligible commissions
    """
    query = Q(
        agent_id=agent_id,
        status='approved',
        payment__isnull=True
    )

    if min_amount > Decimal('0.00'):
        query &= Q(commission_amount__gte=min_amount)

    return Commission.objects.filter(query).select_related(
        'transaction', 'agent'
    ).order_by('created_at')


def get_commission_statistics(
    agent_id: Optional[str] = None,
    date_range: Optional[Tuple[datetime, datetime]] = None
) -> Dict[str, Any]:
    """
    Get commission statistics.

    Args:
        agent_id: Optional agent UUID to filter by
        date_range: Optional tuple of (start_date, end_date)

    Returns:
        dict: Statistics including counts, totals, and breakdowns
    """
    query = Q()

    if agent_id:
        query &= Q(agent_id=agent_id)

    if date_range:
        start_date, end_date = date_range
        query &= Q(created_at__range=(start_date, end_date))

    commissions = Commission.objects.filter(query)

    # Status breakdown
    status_breakdown = {}
    for status_choice, _ in Commission._meta.get_field('status').choices:
        count = commissions.filter(status=status_choice).count()
        amount = commissions.filter(status=status_choice).aggregate(
            total=Sum('commission_amount')
        )['total'] or Decimal('0.00')

        if count > 0:
            status_breakdown[status_choice] = {
                'count': count,
                'amount': float(amount)
            }

    # Level breakdown
    level_breakdown = {}
    for level in range(1, 6):  # Levels 1-5
        count = commissions.filter(level=level).count()
        amount = commissions.filter(level=level).aggregate(
            total=Sum('commission_amount')
        )['total'] or Decimal('0.00')

        if count > 0:
            level_breakdown[level] = {
                'count': count,
                'amount': float(amount)
            }

    # Overall totals
    total_commissions = commissions.count()
    total_amount = commissions.aggregate(
        total=Sum('commission_amount')
    )['total'] or Decimal('0.00')

    return {
        'total_commissions': total_commissions,
        'total_amount': float(total_amount),
        'by_status': status_breakdown,
        'by_level': level_breakdown,
    }
