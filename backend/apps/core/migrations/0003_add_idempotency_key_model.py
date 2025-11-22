"""
Migration to add IdempotencyKey model for preventing duplicate operations.

This migration adds:
- IdempotencyKey model to track and cache request/response pairs
- Indexes for efficient lookup and expiration queries
- Foreign key to User model for tracking who made requests
"""

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='IdempotencyKey',
            fields=[
                ('id', models.UUIDField(
                    default=uuid.uuid4,
                    editable=False,
                    primary_key=True,
                    serialize=False
                )),
                ('key', models.CharField(
                    db_index=True,
                    help_text='Unique idempotency key from client (max 255 characters)',
                    max_length=255,
                    unique=True,
                    verbose_name='idempotency key'
                )),
                ('request_path', models.CharField(
                    help_text='API endpoint path that was requested',
                    max_length=500,
                    verbose_name='request path'
                )),
                ('request_method', models.CharField(
                    help_text='HTTP method (POST, PUT, PATCH, DELETE)',
                    max_length=10,
                    verbose_name='request method'
                )),
                ('request_body_hash', models.CharField(
                    help_text='SHA256 hash of request body for replay detection',
                    max_length=64,
                    verbose_name='request body hash'
                )),
                ('response_status', models.IntegerField(
                    help_text='HTTP status code of the cached response',
                    verbose_name='response status'
                )),
                ('response_body', models.JSONField(
                    help_text='JSON response body to return on replay',
                    verbose_name='response body'
                )),
                ('response_headers', models.JSONField(
                    blank=True,
                    default=dict,
                    help_text='HTTP headers from the original response',
                    verbose_name='response headers'
                )),
                ('ip_address', models.GenericIPAddressField(
                    blank=True,
                    help_text='IP address of the client',
                    null=True,
                    verbose_name='IP address'
                )),
                ('user_agent', models.CharField(
                    blank=True,
                    help_text='Client user agent string',
                    max_length=500,
                    verbose_name='user agent'
                )),
                ('created_at', models.DateTimeField(
                    auto_now_add=True,
                    db_index=True,
                    help_text='When the key was first created',
                    verbose_name='created at'
                )),
                ('expires_at', models.DateTimeField(
                    db_index=True,
                    help_text='When the key expires (24 hours from creation)',
                    verbose_name='expires at'
                )),
                ('user', models.ForeignKey(
                    blank=True,
                    help_text='User who made the request (if authenticated)',
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='idempotency_keys',
                    to=settings.AUTH_USER_MODEL,
                    verbose_name='user'
                )),
            ],
            options={
                'verbose_name': 'idempotency key',
                'verbose_name_plural': 'idempotency keys',
                'db_table': 'idempotency_keys',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='idempotencykey',
            index=models.Index(
                fields=['key', 'expires_at'],
                name='idx_key_expires'
            ),
        ),
        migrations.AddIndex(
            model_name='idempotencykey',
            index=models.Index(
                fields=['created_at'],
                name='idx_created'
            ),
        ),
        migrations.AddIndex(
            model_name='idempotencykey',
            index=models.Index(
                fields=['user', 'created_at'],
                name='idx_user_created'
            ),
        ),
    ]
