"""
Reporting and analytics Celery tasks

This module handles all reporting-related background tasks including:
- Daily agent performance metrics aggregation
- Monthly performance rollup
- Executive dashboard generation
- Analytics data warehouse updates
"""

import logging
from decimal import Decimal
from datetime import timedelta, date
from typing import Optional

from celery import shared_task
from django.db import transaction as db_transaction
from django.db.models import Sum, Count, Avg, Max, Min, F, Q
from django.utils import timezone

from apps.reports.models import FactAgentPerformanceDaily, FactAgentPerformanceMonthly
from apps.agents.models import Agent
from apps.transactions.models import Transaction
from apps.commissions.models import Commission
from apps.referrals.models import ReferralClick

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def generate_agent_performance_daily(self, target_date: Optional[str] = None) -> dict:
    """
    Generate daily performance metrics for all active agents.

    This task aggregates data from transactions, commissions, and referrals
    to create a snapshot of agent performance for a specific date.

    Args:
        target_date: Date string in YYYY-MM-DD format (default: yesterday)

    Returns:
        dict: Summary of generated metrics
    """
    try:
        # Parse target date (default to yesterday)
        if target_date:
            target = date.fromisoformat(target_date)
        else:
            target = (timezone.now() - timedelta(days=1)).date()

        logger.info(f"Generating daily agent performance metrics for {target}")

        # Get start and end of target date
        start_datetime = timezone.make_aware(
            timezone.datetime.combine(target, timezone.datetime.min.time())
        )
        end_datetime = timezone.make_aware(
            timezone.datetime.combine(target, timezone.datetime.max.time())
        )

        # Get all active agents
        agents = Agent.objects.filter(status='active')

        records_created = 0
        records_updated = 0
        errors = []

        for agent in agents:
            try:
                with db_transaction.atomic():
                    # Calculate metrics for this agent

                    # Sales metrics (direct referrals only)
                    sales_data = Transaction.objects.filter(
                        referred_by_agent=agent,
                        status='completed',
                        completed_at__gte=start_datetime,
                        completed_at__lte=end_datetime
                    ).aggregate(
                        total_sales=Sum('total_amount'),
                        sales_count=Count('id'),
                        avg_sale=Avg('total_amount')
                    )

                    # Commission metrics
                    commission_data = Commission.objects.filter(
                        agent=agent,
                        created_at__gte=start_datetime,
                        created_at__lte=end_datetime
                    ).aggregate(
                        total_commissions=Sum('commission_amount'),
                        commission_count=Count('id'),
                        commissions_pending=Count('id', filter=Q(status='pending')),
                        commissions_approved=Count('id', filter=Q(status='approved')),
                        commissions_paid=Count('id', filter=Q(status='paid'))
                    )

                    # Referral metrics
                    referral_data = ReferralClick.objects.filter(
                        agent=agent,
                        clicked_at__gte=start_datetime,
                        clicked_at__lte=end_datetime
                    ).aggregate(
                        total_clicks=Count('id'),
                        unique_clicks=Count('id', filter=Q(is_unique_visitor=True)),
                        conversions=Count('id', filter=Q(converted=True)),
                        total_conversion_value=Sum('conversion_value')
                    )

                    # Calculate conversion rate
                    conversion_rate = Decimal('0.00')
                    if referral_data['total_clicks'] and referral_data['total_clicks'] > 0:
                        conversion_rate = (
                            Decimal(referral_data['conversions'] or 0) /
                            Decimal(referral_data['total_clicks'])
                        ) * 100

                    # New referrals (customers referred)
                    new_referrals = Transaction.objects.filter(
                        referred_by_agent=agent,
                        created_at__gte=start_datetime,
                        created_at__lte=end_datetime
                    ).values('customer').distinct().count()

                    # Team metrics (downline agents)
                    team_size = Agent.objects.filter(
                        parent_agent=agent,
                        status='active'
                    ).count()

                    # Extract date components
                    year = target.year
                    month = target.month
                    quarter = (month - 1) // 3 + 1
                    week = target.isocalendar()[1]
                    day_of_week = target.weekday()
                    day_of_month = target.day
                    day_of_year = target.timetuple().tm_yday

                    # Create or update performance record
                    performance, created = FactAgentPerformanceDaily.objects.update_or_create(
                        agent=agent,
                        date=target,
                        defaults={
                            'agent_code': agent.agent_code,
                            'agent_tier_level': agent.tier_level,
                            'year': year,
                            'month': month,
                            'quarter': quarter,
                            'week': week,
                            'day_of_week': day_of_week,
                            'day_of_month': day_of_month,
                            'day_of_year': day_of_year,
                            'total_sales': sales_data['total_sales'] or Decimal('0.00'),
                            'sales_count': sales_data['sales_count'] or 0,
                            'average_sale_amount': sales_data['avg_sale'] or Decimal('0.00'),
                            'total_commissions': commission_data['total_commissions'] or Decimal('0.00'),
                            'commission_count': commission_data['commission_count'] or 0,
                            'commissions_pending': commission_data['commissions_pending'] or 0,
                            'commissions_approved': commission_data['commissions_approved'] or 0,
                            'commissions_paid': commission_data['commissions_paid'] or 0,
                            'total_clicks': referral_data['total_clicks'] or 0,
                            'unique_clicks': referral_data['unique_clicks'] or 0,
                            'conversions': referral_data['conversions'] or 0,
                            'conversion_rate': conversion_rate,
                            'total_conversion_value': referral_data['total_conversion_value'] or Decimal('0.00'),
                            'new_referrals': new_referrals,
                            'team_size': team_size,
                            'calculated_at': timezone.now(),
                        }
                    )

                    if created:
                        records_created += 1
                    else:
                        records_updated += 1

                    logger.debug(
                        f"Generated daily performance for agent {agent.agent_code} on {target}: "
                        f"Sales: {sales_data['total_sales']}, Commissions: {commission_data['total_commissions']}"
                    )

            except Exception as e:
                logger.error(f"Error generating daily performance for agent {agent.id} on {target}: {e}")
                errors.append({
                    'agent_id': str(agent.id),
                    'agent_code': agent.agent_code,
                    'error': str(e),
                })

        return {
            'success': True,
            'date': target.isoformat(),
            'records_created': records_created,
            'records_updated': records_updated,
            'total_agents': agents.count(),
            'errors': errors,
        }

    except Exception as e:
        logger.exception(f"Error generating daily agent performance metrics: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def generate_agent_performance_monthly(self, year: Optional[int] = None, month: Optional[int] = None) -> dict:
    """
    Generate monthly performance rollup for all active agents.

    This task aggregates daily performance data into monthly summaries.

    Args:
        year: Target year (default: last month)
        month: Target month (default: last month)

    Returns:
        dict: Summary of generated monthly metrics
    """
    try:
        # Default to last month
        if not year or not month:
            last_month = (timezone.now().replace(day=1) - timedelta(days=1))
            year = last_month.year
            month = last_month.month

        logger.info(f"Generating monthly agent performance metrics for {year}-{month:02d}")

        # Get all active agents
        agents = Agent.objects.filter(status='active')

        records_created = 0
        records_updated = 0
        errors = []

        for agent in agents:
            try:
                with db_transaction.atomic():
                    # Aggregate daily performance for the month
                    daily_metrics = FactAgentPerformanceDaily.objects.filter(
                        agent=agent,
                        year=year,
                        month=month
                    ).aggregate(
                        total_sales=Sum('total_sales'),
                        sales_count=Sum('sales_count'),
                        avg_sale_amount=Avg('average_sale_amount'),
                        total_commissions=Sum('total_commissions'),
                        commission_count=Sum('commission_count'),
                        commissions_paid_sum=Sum('commissions_paid'),
                        total_clicks=Sum('total_clicks'),
                        unique_clicks=Sum('unique_clicks'),
                        conversions=Sum('conversions'),
                        total_conversion_value=Sum('total_conversion_value'),
                        new_referrals=Sum('new_referrals'),
                        max_team_size=Max('team_size'),
                        days_active=Count('id', filter=Q(sales_count__gt=0))
                    )

                    # Calculate conversion rate
                    conversion_rate = Decimal('0.00')
                    if daily_metrics['total_clicks'] and daily_metrics['total_clicks'] > 0:
                        conversion_rate = (
                            Decimal(daily_metrics['conversions'] or 0) /
                            Decimal(daily_metrics['total_clicks'])
                        ) * 100

                    # Calculate quarter
                    quarter = (month - 1) // 3 + 1

                    # Create or update monthly performance record
                    performance, created = FactAgentPerformanceMonthly.objects.update_or_create(
                        agent=agent,
                        year=year,
                        month=month,
                        defaults={
                            'agent_code': agent.agent_code,
                            'agent_tier_level': agent.tier_level,
                            'quarter': quarter,
                            'total_sales': daily_metrics['total_sales'] or Decimal('0.00'),
                            'sales_count': daily_metrics['sales_count'] or 0,
                            'average_sale_amount': daily_metrics['avg_sale_amount'] or Decimal('0.00'),
                            'total_commissions': daily_metrics['total_commissions'] or Decimal('0.00'),
                            'commission_count': daily_metrics['commission_count'] or 0,
                            'commissions_paid': daily_metrics['commissions_paid_sum'] or 0,
                            'total_clicks': daily_metrics['total_clicks'] or 0,
                            'unique_clicks': daily_metrics['unique_clicks'] or 0,
                            'conversions': daily_metrics['conversions'] or 0,
                            'conversion_rate': conversion_rate,
                            'total_conversion_value': daily_metrics['total_conversion_value'] or Decimal('0.00'),
                            'new_referrals': daily_metrics['new_referrals'] or 0,
                            'team_size': daily_metrics['max_team_size'] or 0,
                            'days_active': daily_metrics['days_active'] or 0,
                            'calculated_at': timezone.now(),
                        }
                    )

                    if created:
                        records_created += 1
                    else:
                        records_updated += 1

            except Exception as e:
                logger.error(f"Error generating monthly performance for agent {agent.id}: {e}")
                errors.append({
                    'agent_id': str(agent.id),
                    'agent_code': agent.agent_code,
                    'error': str(e),
                })

        return {
            'success': True,
            'year': year,
            'month': month,
            'records_created': records_created,
            'records_updated': records_updated,
            'total_agents': agents.count(),
            'errors': errors,
        }

    except Exception as e:
        logger.exception(f"Error generating monthly agent performance metrics: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=600,
    soft_time_limit=570
)
def update_daily_analytics(self) -> dict:
    """
    Master task to update all daily analytics.

    This task orchestrates the daily analytics pipeline:
    1. Generate daily agent performance
    2. Update monthly rollup if end of month
    3. Generate executive dashboard

    Returns:
        dict: Summary of analytics update
    """
    try:
        yesterday = (timezone.now() - timedelta(days=1)).date()

        # Generate daily agent performance
        daily_result = generate_agent_performance_daily.delay(yesterday.isoformat())

        # If end of month, generate monthly rollup
        if yesterday.day == 1:  # First day of month = end of previous month
            prev_month = yesterday - timedelta(days=1)
            monthly_result = generate_agent_performance_monthly.delay(
                prev_month.year,
                prev_month.month
            )
        else:
            monthly_result = None

        # Generate executive dashboard
        dashboard_result = generate_executive_dashboard.delay()

        return {
            'success': True,
            'date': yesterday.isoformat(),
            'daily_task_id': daily_result.id,
            'monthly_task_id': monthly_result.id if monthly_result else None,
            'dashboard_task_id': dashboard_result.id,
        }

    except Exception as e:
        logger.exception(f"Error updating daily analytics: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=600,
    soft_time_limit=570
)
def generate_executive_dashboard(self) -> dict:
    """
    Generate executive dashboard summary data.

    This task creates high-level metrics for the executive dashboard:
    - Top performing agents
    - Revenue trends
    - Commission payout trends
    - Overall system health

    Returns:
        dict: Executive dashboard data
    """
    try:
        today = timezone.now().date()
        month_start = today.replace(day=1)
        week_start = today - timedelta(days=today.weekday())

        # Overall platform metrics
        platform_metrics = {
            'total_agents': Agent.objects.filter(status='active').count(),
            'total_customers': Transaction.objects.filter(status='completed').values('customer').distinct().count(),
        }

        # Revenue metrics (this month)
        revenue_this_month = Transaction.objects.filter(
            status='completed',
            completed_at__gte=month_start,
            completed_at__lte=timezone.now()
        ).aggregate(
            total_revenue=Sum('total_amount'),
            transaction_count=Count('id')
        )

        # Commission metrics (this month)
        commission_this_month = Commission.objects.filter(
            created_at__gte=month_start,
            created_at__lte=timezone.now()
        ).aggregate(
            total_commissions=Sum('commission_amount'),
            pending=Sum('commission_amount', filter=Q(status='pending')),
            approved=Sum('commission_amount', filter=Q(status='approved')),
            paid=Sum('commission_amount', filter=Q(status='paid'))
        )

        # Top performers (this month)
        top_agents = FactAgentPerformanceDaily.objects.filter(
            date__gte=month_start,
            date__lte=today
        ).values('agent_id', 'agent_code').annotate(
            total_sales=Sum('total_sales'),
            total_commissions=Sum('total_commissions'),
            total_referrals=Sum('new_referrals')
        ).order_by('-total_sales')[:10]

        # Growth trends (compare this month to last month)
        last_month_start = (month_start - timedelta(days=1)).replace(day=1)
        last_month_end = month_start - timedelta(days=1)

        last_month_revenue = Transaction.objects.filter(
            status='completed',
            completed_at__gte=last_month_start,
            completed_at__lte=last_month_end
        ).aggregate(
            total_revenue=Sum('total_amount')
        )['total_revenue'] or Decimal('0.00')

        current_revenue = revenue_this_month['total_revenue'] or Decimal('0.00')

        # Calculate growth rate
        if last_month_revenue > 0:
            revenue_growth = ((current_revenue - last_month_revenue) / last_month_revenue) * 100
        else:
            revenue_growth = Decimal('0.00')

        dashboard_data = {
            'generated_at': timezone.now().isoformat(),
            'period': {
                'month_start': month_start.isoformat(),
                'today': today.isoformat(),
            },
            'platform': platform_metrics,
            'revenue': {
                'this_month': float(current_revenue),
                'last_month': float(last_month_revenue),
                'growth_rate': float(revenue_growth),
                'transaction_count': revenue_this_month['transaction_count'] or 0,
            },
            'commissions': {
                'total': float(commission_this_month['total_commissions'] or 0),
                'pending': float(commission_this_month['pending'] or 0),
                'approved': float(commission_this_month['approved'] or 0),
                'paid': float(commission_this_month['paid'] or 0),
            },
            'top_agents': [
                {
                    'agent_code': agent['agent_code'],
                    'total_sales': float(agent['total_sales']),
                    'total_commissions': float(agent['total_commissions']),
                    'total_referrals': agent['total_referrals'],
                }
                for agent in top_agents
            ]
        }

        logger.info(f"Generated executive dashboard: {platform_metrics['total_agents']} agents, {current_revenue} revenue")

        return {
            'success': True,
            'dashboard': dashboard_data,
        }

    except Exception as e:
        logger.exception(f"Error generating executive dashboard: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def backfill_agent_performance(self, start_date: str, end_date: str) -> dict:
    """
    Backfill agent performance data for a date range.

    Useful for populating historical data or fixing missing data.

    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format

    Returns:
        dict: Backfill summary
    """
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)

        logger.info(f"Backfilling agent performance from {start} to {end}")

        current_date = start
        dates_processed = []
        errors = []

        while current_date <= end:
            try:
                result = generate_agent_performance_daily.delay(current_date.isoformat())
                dates_processed.append({
                    'date': current_date.isoformat(),
                    'task_id': result.id,
                })

            except Exception as e:
                logger.error(f"Error backfilling data for {current_date}: {e}")
                errors.append({
                    'date': current_date.isoformat(),
                    'error': str(e),
                })

            current_date += timedelta(days=1)

        return {
            'success': True,
            'start_date': start_date,
            'end_date': end_date,
            'dates_processed': len(dates_processed),
            'errors': errors,
            'results': dates_processed,
        }

    except Exception as e:
        logger.exception(f"Error backfilling agent performance: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }
