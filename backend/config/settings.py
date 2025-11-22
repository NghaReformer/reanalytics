"""
Django settings for ReAnalytics & Consulting project.
"""

import os
from pathlib import Path
from datetime import timedelta
import environ

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent

# Initialize environment variables
env = environ.Env(
    DEBUG=(bool, False),
    SECRET_KEY=(str, 'dev-secret-key-change-in-production'),
    ALLOWED_HOSTS=(list, ['localhost', '127.0.0.1']),
)

# Read .env file if it exists
env_file = BASE_DIR / '.env'  # Look in backend directory
if env_file.exists():
    environ.Env.read_env(str(env_file))

# SECURITY SETTINGS
SECRET_KEY = env('SECRET_KEY')
DEBUG = env('DEBUG')
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS')

# Application definition
INSTALLED_APPS = [
    # Django apps
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third party apps
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'django_celery_beat',
    'drf_spectacular',
    'drf_spectacular_sidecar',  # Swagger UI static files
    'django_filters',

    # Local apps
    'apps.users',
    'apps.agents',
    'apps.customers',
    'apps.schools',
    'apps.geography',
    'apps.products',
    'apps.subscriptions',
    'apps.transactions',
    'apps.commissions',
    'apps.payments',
    'apps.referrals',
    'apps.testimonials',
    'apps.reports',
    'apps.quickbooks',
    'apps.audit',
    'apps.core',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'apps.core.middleware.CorrelationIDMiddleware',
    'apps.core.middleware.IPBlockingMiddleware',
    'apps.core.middleware.MaintenanceModeMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'apps.core.middleware.IdempotencyMiddleware',  # Process after auth to access request.user
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'apps.core.middleware.SecurityHeadersMiddleware',
    'apps.core.middleware.RequestLoggingMiddleware',
    'apps.core.middleware.RateLimitHeadersMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database
DATABASES = {
    'default': env.db('DATABASE_URL', default='postgresql://postgres:postgres@db:5432/reanalytics'),
}

# Database Connection Pooling
# https://docs.djangoproject.com/en/5.1/ref/databases/#persistent-connections

# Connection pool settings for production
DATABASES['default']['CONN_MAX_AGE'] = env.int('DB_CONN_MAX_AGE', default=600)  # 10 minutes
DATABASES['default']['CONN_HEALTH_CHECKS'] = True  # Enable connection health checks

# PostgreSQL-specific connection options
DATABASES['default']['OPTIONS'] = {
    'connect_timeout': 10,
    'options': '-c statement_timeout=30000',  # 30 second query timeout
    'keepalives': 1,
    'keepalives_idle': 30,
    'keepalives_interval': 10,
    'keepalives_count': 5,
}

# Connection pool sizing (use with pgBouncer in production)
# For high-traffic production, configure pool size via pgBouncer
if not DEBUG:
    # These are suggestions - actual pooling should be handled by pgBouncer
    pool_size = env.int('DB_POOL_SIZE', default=20)
    max_overflow = env.int('DB_POOL_MAX_OVERFLOW', default=10)

# Wrap each request in a transaction for data integrity
DATABASES['default']['ATOMIC_REQUESTS'] = True

# Custom User Model
AUTH_USER_MODEL = 'users.User'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8}
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static'] if (BASE_DIR / 'static').exists() else []

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# REST Framework Configuration
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
        'apps.core.throttling.BurstRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour',
        'burst': '60/minute',
        'login': '5/minute',
        'payment': '30/minute',
        'registration': '5/minute',
        'webhook': '100/minute',
        'admin': '5000/hour',
    },
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 50,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
        'rest_framework.parsers.MultiPartParser',
        'rest_framework.parsers.FormParser',
    ],
    'EXCEPTION_HANDLER': 'rest_framework.views.exception_handler',
    'NUM_PROXIES': env.int('NUM_PROXIES', default=0),  # Set to number of proxies if behind load balancer
}

# JWT Settings
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
}

# CORS Settings
CORS_ALLOWED_ORIGINS = env.list(
    'CORS_ALLOWED_ORIGINS',
    default=['http://localhost:3000', 'http://127.0.0.1:3000']
)
CORS_ALLOW_CREDENTIALS = True

# Redis Configuration
REDIS_URL = env('REDIS_URL', default='redis://redis:6379/0')

# Celery Configuration
CELERY_BROKER_URL = env('CELERY_BROKER_URL', default='redis://redis:6379/0')
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND', default='redis://redis:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 minutes

# Caching
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
        'KEY_PREFIX': 'reanalytics',
        'TIMEOUT': 300,
    }
}

# Email Configuration (Brevo/Sendinblue)
EMAIL_BACKEND = 'anymail.backends.sendinblue.EmailBackend'
ANYMAIL = {
    'SENDINBLUE_API_KEY': env('BREVO_API_KEY', default=''),
}
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='noreply@reanalytics.com')
SERVER_EMAIL = DEFAULT_FROM_EMAIL

# Stripe Configuration
STRIPE_PUBLIC_KEY = env('STRIPE_PUBLIC_KEY', default='')
STRIPE_SECRET_KEY = env('STRIPE_SECRET_KEY', default='')
STRIPE_WEBHOOK_SECRET = env('STRIPE_WEBHOOK_SECRET', default='')

# PayPal Configuration
PAYPAL_MODE = env('PAYPAL_MODE', default='sandbox')
PAYPAL_CLIENT_ID = env('PAYPAL_CLIENT_ID', default='')
PAYPAL_CLIENT_SECRET = env('PAYPAL_CLIENT_SECRET', default='')
PAYPAL_WEBHOOK_ID = env('PAYPAL_WEBHOOK_ID', default='')  # Required for webhook signature verification

# Webhook Security
# SECURITY: IP whitelisting for webhooks (enabled in production, can disable for local testing)
WEBHOOK_IP_WHITELIST_ENABLED = env.bool('WEBHOOK_IP_WHITELIST_ENABLED', default=not DEBUG)

# QuickBooks Configuration
QUICKBOOKS_CLIENT_ID = env('QUICKBOOKS_CLIENT_ID', default='')
QUICKBOOKS_CLIENT_SECRET = env('QUICKBOOKS_CLIENT_SECRET', default='')
QUICKBOOKS_ENVIRONMENT = env('QUICKBOOKS_ENVIRONMENT', default='sandbox')
QUICKBOOKS_REDIRECT_URI = env('QUICKBOOKS_REDIRECT_URI', default='http://localhost:8000/api/v1/quickbooks/callback')

# Sentry Configuration (Error Tracking)
SENTRY_DSN = env('SENTRY_DSN', default='')
# Only initialize Sentry if DSN is valid (not a placeholder)
if SENTRY_DSN and 'xxxxx' not in SENTRY_DSN and SENTRY_DSN.startswith('https://'):
    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.celery import CeleryIntegration

    try:
        sentry_sdk.init(
            dsn=SENTRY_DSN,
            integrations=[
                DjangoIntegration(),
                CeleryIntegration(),
            ],
            traces_sample_rate=0.1,
            send_default_pii=False,
            environment='development' if DEBUG else 'production',
        )
    except Exception as e:
        print(f"Warning: Failed to initialize Sentry: {e}")

# API Documentation
SPECTACULAR_SETTINGS = {
    # Metadata
    'TITLE': 'ReAnalytics & Consulting API',
    'DESCRIPTION': '''
    Comprehensive multi-level referral marketing platform API.

    ## Features
    - Multi-level agent referral system (3 levels: 10%, 5%, 2%)
    - Subscription billing with automated renewals
    - Commission calculations and payments
    - Stripe and PayPal payment processing
    - QuickBooks accounting integration
    - Comprehensive audit logging

    ## Authentication
    This API uses JWT (JSON Web Tokens) for authentication.

    1. Obtain tokens: POST /api/v1/auth/login/
    2. Use access token in header: `Authorization: Bearer <access_token>`
    3. Refresh when expired: POST /api/v1/auth/refresh/

    ## Rate Limiting
    - Authenticated: 1000 requests/hour
    - Unauthenticated: 100 requests/hour

    ## Pagination
    All list endpoints support pagination:
    - `?page=1` - Page number (default: 1)
    - `?page_size=50` - Items per page (default: 50, max: 100)

    ## Filtering
    Many endpoints support filtering via query parameters.
    See individual endpoint documentation for available filters.
    ''',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'SCHEMA_PATH_PREFIX': r'/api/v1',
    'COMPONENT_SPLIT_REQUEST': True,

    # Allow public access to schema and docs
    'SERVE_PERMISSIONS': ['rest_framework.permissions.AllowAny'],

    # Server URLs for Swagger UI
    'SERVERS': [
        {'url': 'http://localhost:7000', 'description': 'Local development server (port 7000)'},
        {'url': 'http://localhost:8000', 'description': 'Alternative development server (port 8000)'},
        {'url': 'https://api.reanalytics.com', 'description': 'Production server'},
    ],

    # API Behavior
    'SCHEMA_COERCE_PATH_PK': True,
    'SCHEMA_COERCE_METHOD_NAMES': {
        'list': 'list',
        'retrieve': 'get',
        'create': 'create',
        'update': 'update',
        'partial_update': 'patch',
        'destroy': 'delete',
    },

    # UI Configuration
    'SWAGGER_UI_DIST': 'SIDECAR',
    'SWAGGER_UI_FAVICON_HREF': 'SIDECAR',
    'REDOC_DIST': 'SIDECAR',
    'SWAGGER_UI_SETTINGS': {
        'deepLinking': True,
        'persistAuthorization': True,
        'displayOperationId': True,
        'filter': True,
        'tryItOutEnabled': True,
    },

    # Security
    'SERVE_AUTHENTICATION': ['rest_framework.authentication.SessionAuthentication'],

    # Tags
    'TAGS': [
        {'name': 'Authentication', 'description': 'User authentication and JWT token management'},
        {'name': 'Users', 'description': 'User account management'},
        {'name': 'Agents', 'description': 'Agent profiles and referral hierarchy'},
        {'name': 'Customers', 'description': 'Customer management'},
        {'name': 'Products', 'description': 'Product catalog'},
        {'name': 'Subscriptions', 'description': 'Subscription management and billing'},
        {'name': 'Transactions', 'description': 'Transaction processing'},
        {'name': 'Commissions', 'description': 'Commission calculations and payments'},
        {'name': 'Payments', 'description': 'Payment processing (Stripe/PayPal)'},
        {'name': 'QuickBooks', 'description': 'QuickBooks integration'},
        {'name': 'Audit', 'description': 'Audit logs and data access tracking'},
        {'name': 'Reports', 'description': 'Analytics and reporting'},
        {'name': 'Geography', 'description': 'Geographic data (countries, states, cities)'},
        {'name': 'Schools', 'description': 'Educational institutions management'},
        {'name': 'Referrals', 'description': 'Referral tracking and management'},
        {'name': 'Testimonials', 'description': 'Customer testimonials'},
        {'name': 'Core', 'description': 'Core system utilities and health checks'},
    ],

    # Security Schemes
    'SECURITY': [{'BearerAuth': []}],
    'APPEND_COMPONENTS': {
        'securitySchemes': {
            'BearerAuth': {
                'type': 'http',
                'scheme': 'bearer',
                'bearerFormat': 'JWT',
                'description': 'JWT access token obtained from /api/v1/auth/login/',
            }
        }
    },

    # Component customization
    'PREPROCESSING_HOOKS': [
        'drf_spectacular.hooks.preprocess_exclude_path_format',
    ],
    'POSTPROCESSING_HOOKS': [],

    # Enum handling
    'ENUM_NAME_OVERRIDES': {},

    # Serializer extensions
    'COMPONENT_SPLIT_PATCH': True,
    'COMPONENT_NO_READ_ONLY_REQUIRED': True,
}

# Security Settings for Production
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    X_FRAME_OPTIONS = 'DENY'

# Logging Configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'filters': {
        'require_debug_true': {
            '()': 'django.utils.log.RequireDebugTrue',
        },
    },
    'handlers': {
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'simple'
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': env('DJANGO_LOG_LEVEL', default='INFO'),
            'propagate': False,
        },
        'apps': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# File logging handler (optional, only in production)
if not DEBUG:
    LOGGING['handlers']['file'] = {
        'level': 'INFO',
        'class': 'logging.FileHandler',
        'filename': BASE_DIR / 'logs' / 'django.log',
        'formatter': 'verbose',
    }
    LOGGING['loggers']['apps']['handlers'].append('file')

# Create logs directory if it doesn't exist (only in production)
if not DEBUG:
    LOGS_DIR = BASE_DIR / 'logs'
    LOGS_DIR.mkdir(exist_ok=True)

# Business Configuration (can be overridden in database)
COMPANY_NAME = 'ReAnalytics & Consulting'
COMPANY_SHORT_NAME = 'ReAnalytics'

# Commission Defaults
COMMISSION_DEFAULTS = {
    'level_1_rate': 10.00,  # 10%
    'level_2_rate': 5.00,   # 5%
    'level_3_rate': 2.00,   # 2%
    'minimum_payout': 10.00,  # $10
    'payment_frequency': 'weekly',  # weekly, bi-weekly, monthly
}

# Branding Defaults
BRANDING_DEFAULTS = {
    'primary_color': '#3b4cca',
    'secondary_color': '#f9ed32',
    'accent_color_1': '#ff1f8f',
    'accent_color_2': '#00d084',
    'logo_url': '/static/images/logo.png',
    'favicon_url': '/static/images/favicon.ico',
    'theme_mode': 'light',
}
