"""
Management command to check database connection pool status
"""

from django.core.management.base import BaseCommand
from django.db import connection
from django.conf import settings


class Command(BaseCommand):
    help = 'Check database connection pool status and active connections'

    def handle(self, *args, **options):
        """
        Display database connection statistics including:
        - Total connections
        - Active connections
        - Idle connections
        - Idle in transaction connections
        - Max connections limit
        - Long-running queries
        """
        self.stdout.write(self.style.HTTP_INFO('Checking database connection status...'))
        self.stdout.write('')

        try:
            with connection.cursor() as cursor:
                # Check active connections
                cursor.execute("""
                    SELECT count(*) as total_connections,
                           count(*) FILTER (WHERE state = 'active') as active,
                           count(*) FILTER (WHERE state = 'idle') as idle,
                           count(*) FILTER (WHERE state = 'idle in transaction') as idle_in_txn
                    FROM pg_stat_activity
                    WHERE datname = current_database();
                """)

                result = cursor.fetchone()

                self.stdout.write(self.style.SUCCESS('Database Connection Status:'))
                self.stdout.write(f'  Total Connections: {result[0]}')
                self.stdout.write(f'  Active: {result[1]}')
                self.stdout.write(f'  Idle: {result[2]}')
                self.stdout.write(f'  Idle in Transaction: {result[3]}')

                if result[3] > 0:
                    self.stdout.write(self.style.WARNING(
                        f'  Warning: {result[3]} idle in transaction connection(s) detected'
                    ))

                self.stdout.write('')

                # Check connection limits
                cursor.execute("SHOW max_connections;")
                max_conn = cursor.fetchone()[0]
                self.stdout.write(f'  PostgreSQL Max Connections: {max_conn}')

                # Calculate usage percentage
                usage_percent = (result[0] / int(max_conn)) * 100
                self.stdout.write(f'  Connection Pool Usage: {usage_percent:.1f}%')

                if usage_percent > 80:
                    self.stdout.write(self.style.WARNING(
                        '  Warning: Connection pool usage above 80%!'
                    ))

                self.stdout.write('')

                # Check long-running queries
                cursor.execute("""
                    SELECT pid, now() - query_start as duration, state, query
                    FROM pg_stat_activity
                    WHERE state = 'active'
                      AND now() - query_start > interval '10 seconds'
                      AND query NOT LIKE '%pg_stat_activity%'
                    ORDER BY duration DESC
                    LIMIT 5;
                """)

                long_queries = cursor.fetchall()
                if long_queries:
                    self.stdout.write(self.style.WARNING('Long-running queries (>10 seconds):'))
                    for pid, duration, state, query in long_queries:
                        self.stdout.write(f'  PID {pid}: {duration}')
                        self.stdout.write(f'    State: {state}')
                        query_preview = query[:100] + '...' if len(query) > 100 else query
                        self.stdout.write(f'    Query: {query_preview}')
                        self.stdout.write('')
                else:
                    self.stdout.write(self.style.SUCCESS('No long-running queries detected'))

                self.stdout.write('')

                # Show Django connection settings
                self.stdout.write(self.style.HTTP_INFO('Django Connection Pool Settings:'))
                self.stdout.write(f'  CONN_MAX_AGE: {settings.DATABASES["default"].get("CONN_MAX_AGE", "Not set")} seconds')
                self.stdout.write(f'  CONN_HEALTH_CHECKS: {settings.DATABASES["default"].get("CONN_HEALTH_CHECKS", False)}')
                self.stdout.write(f'  ATOMIC_REQUESTS: {settings.DATABASES["default"].get("ATOMIC_REQUESTS", False)}')

                self.stdout.write('')

                # Check for blocked queries (waiting for locks)
                cursor.execute("""
                    SELECT
                        blocked_locks.pid AS blocked_pid,
                        blocked_activity.usename AS blocked_user,
                        blocking_locks.pid AS blocking_pid,
                        blocking_activity.usename AS blocking_user,
                        blocked_activity.query AS blocked_statement,
                        blocking_activity.query AS blocking_statement
                    FROM pg_catalog.pg_locks blocked_locks
                    JOIN pg_catalog.pg_stat_activity blocked_activity
                        ON blocked_activity.pid = blocked_locks.pid
                    JOIN pg_catalog.pg_locks blocking_locks
                        ON blocking_locks.locktype = blocked_locks.locktype
                        AND blocking_locks.database IS NOT DISTINCT FROM blocked_locks.database
                        AND blocking_locks.relation IS NOT DISTINCT FROM blocked_locks.relation
                        AND blocking_locks.page IS NOT DISTINCT FROM blocked_locks.page
                        AND blocking_locks.tuple IS NOT DISTINCT FROM blocked_locks.tuple
                        AND blocking_locks.virtualxid IS NOT DISTINCT FROM blocked_locks.virtualxid
                        AND blocking_locks.transactionid IS NOT DISTINCT FROM blocked_locks.transactionid
                        AND blocking_locks.classid IS NOT DISTINCT FROM blocked_locks.classid
                        AND blocking_locks.objid IS NOT DISTINCT FROM blocked_locks.objid
                        AND blocking_locks.objsubid IS NOT DISTINCT FROM blocked_locks.objsubid
                        AND blocking_locks.pid != blocked_locks.pid
                    JOIN pg_catalog.pg_stat_activity blocking_activity
                        ON blocking_activity.pid = blocking_locks.pid
                    WHERE NOT blocked_locks.granted
                    LIMIT 5;
                """)

                blocked_queries = cursor.fetchall()
                if blocked_queries:
                    self.stdout.write(self.style.WARNING('Blocked queries detected:'))
                    for blocked_pid, blocked_user, blocking_pid, blocking_user, blocked_stmt, blocking_stmt in blocked_queries:
                        self.stdout.write(f'  Blocked PID {blocked_pid} (user: {blocked_user})')
                        self.stdout.write(f'    by PID {blocking_pid} (user: {blocking_user})')
                        self.stdout.write('')
                else:
                    self.stdout.write(self.style.SUCCESS('No blocked queries detected'))

                self.stdout.write('')
                self.stdout.write(self.style.SUCCESS('Database connection check completed successfully'))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error checking database connections: {str(e)}'))
            raise
