
from django.utils.translation import gettext_lazy as _
from django.conf.locale import LANG_INFO
from pathlib import Path
import environ
# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
import os

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CORS_ALLOWED_ORIGINS=(list, []),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY", default="django-insecure-yt)*au=@xo=b$_f6btdfg_nt@*@p$2)2k9+t14ux!v5xq64sh^")
DEBUG = env("DEBUG")

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS")
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")


LANG_INFO["so"] = {
    "bidi": False,
    "code": "so",
    "name": "Somali",
    "name_local": "Soomaali",
}

# Application definition

INSTALLED_APPS = [
    'unfold',           
    'unfold.contrib.filters',
    'unfold.contrib.forms',

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

        # Third-party
    'rest_framework',
    'corsheaders',
    'django_filters',
    'drf_spectacular',
    'import_export',
    
    # Local Apps
    'apps.core',
    'apps.accounts',
    'apps.beneficiaries',
    'apps.cooperatives',
    'apps.interventions',
    'apps.agtechs',
    'apps.advisories',
    'apps.analytics',
    'apps.audit',
    'apps.callcenter',
    'apps.consent_rights',
    'apps.identity_vault',
    'apps.monitoring',
    'apps.reports',
    'apps.traceability',
    
]


from django.templatetags.static import static

UNFOLD = {
    "SITE_TITLE": "FSRP Beneficiaries Portal Admin",
    "SITE_HEADER": "FSRP Beneficiaries Portal",
    "BORDER_RADIUS": "6px",
    "COLORS": {
        "primary": {
            "50": "240 253 244",
            "100": "220 252 231",
            "200": "187 247 208",
            "300": "134 239 172",
            "400": "74 222 128",
            "500": "34 197 94",
            "600": "22 163 74",
            "700": "21 128 61",
            "800": "22 101 52",
            "900": "20 83 45",
            "950": "5 46 22",
        },
    },
    "STYLES": [
        lambda request: static("css/unfold-secondary-accents.css"),
    ],
}

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'fsrp_beneficiaries_portal_backend.urls'

AUTH_USER_MODEL = 'accounts.CustomUser'

# --- Templates ---
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'template'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.template.context_processors.i18n',   
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'fsrp_beneficiaries_portal_backend.wsgi.application'


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
#     }
# }

DATABASES = {
    'default': {
        'ENGINE': os.getenv('DB_ENGINE', 'django.db.backends.postgresql'),
        'NAME': os.getenv('DB_NAME', 'fsrp_db'),
        'USER': os.getenv('DB_USER', 'user'),
        'PASSWORD': os.getenv('DB_PASSWORD', ''),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'CONN_MAX_AGE': int(os.getenv('DB_CONN_MAX_AGE', '0')),  # 0 = no pooling
        'OPTIONS': {
            'sslmode': os.getenv('DB_SSLMODE', 'prefer'),
        },
    }
}

# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'en'
TIME_ZONE = 'Africa/Nairobi'
USE_I18N = True
USE_TZ = True

LANGUAGES = [
    ('en', _('English')),
    ('sw', _('Kiswahili')),
    ('so', _('Somali')),
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]



# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = "/back-static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration


MAILERS = {
    'default': {
        'BACKEND': env(
            'EMAIL_BACKEND',
            default='django.core.mail.backends.smtp.EmailBackend',
        ),
        'OPTIONS': {
            'host': env('EMAIL_HOST', default='smtp.google.com'),
            'port': env.int('EMAIL_PORT', default=587),
            'use_tls': env.bool('EMAIL_USE_TLS', default=True),
            'use_ssl': env.bool('EMAIL_USE_SSL', default=False),
            'username': env('EMAIL_HOST_USER', default=''),
            'password': env('EMAIL_HOST_PASSWORD', default=''),
            'timeout': env.int('EMAIL_TIMEOUT', default=20),
        },
    },
}

DEFAULT_FROM_EMAIL = env(
    'DEFAULT_FROM_EMAIL',
    default='FSRP Kenya <noreply@fsrp.go.ke>',
)
SERVER_EMAIL = env('SERVER_EMAIL', default=DEFAULT_FROM_EMAIL)





REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication', 
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'apps.core.pagination.StandardResultsSetPagination',
    'PAGE_SIZE': 25,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema', 
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'FSRP Kenya Intelligence & Beneficiaries Portal API',
    'DESCRIPTION': (
        'Official API for the Food Systems Resilience Programme (FSRP) Kenya. '
        'This portal tracks beneficiaries, interventions, cooperatives, agtech partnerships, '
        'advisories, and traceability across 13 target counties.'
    ),
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'CONTACT': {
        'name': 'FSRP Kenya Technical Team',
        'email': 'support@fsrp.go.ke',
        'url': 'https://fsrp.go.ke',
    },
    'LICENSE': {
        'name': 'Government of Kenya | Restricted Use',
    },
    'TERMS_OF_SERVICE': 'https://fsrp.go.ke/terms',
    'TAGS': [
        {'name': 'Auth', 'description': 'Authentication & user management'},
        {'name': 'Identity Vault', 'description': 'PII tokenization and secure storage'},
        {'name': 'Consent & Rights', 'description': 'DPA 2019 consent & data subject requests'},
        {'name': 'Beneficiaries', 'description': 'Beneficiary profiles (FUBT-based)'},
        {'name': 'Cooperatives', 'description': 'SACCOs, FPOs, and CIGs'},
        {'name': 'Interventions', 'description': 'Delivery events and service traceability'},
        {'name': 'Agtechs', 'description': 'OMFP & Agtech integrations'},
        {'name': 'Advisories', 'description': 'SMS/USSD advisory campaigns'},
        {'name': 'Traceability', 'description': 'End-to-end beneficiary journey'},
        {'name': 'Monitoring', 'description': 'KPIs and data quality'},
        {'name': 'Call Center', 'description': 'Call logs & callback queue'},
        {'name': 'Analytics', 'description': 'Privacy-preserving dashboards'},
        {'name': 'Reports', 'description': 'CSV/Excel/PDF exports'},
        {'name': 'Audit', 'description': 'Immutable access & incident logs'},
    ],
    'SWAGGER_UI_SETTINGS': {
        'deepLinking': True,
        'persistAuthorization': True,
        'displayOperationId': True,
        'filter': True,
        'defaultModelsExpandDepth': 2,
        'defaultModelExpandDepth': 2,
        'docExpansion': 'none',
        'tagsSorter': 'alpha',
        'operationsSorter': 'alpha',
    },
    'SWAGGER_UI_FAVICON_HREF': '/static/img/favicon.ico',
    'REDOC_DIST': 'SIDECAR',
    'COMPONENT_SPLIT_REQUEST': True,
    'SORT_OPERATIONS': True,
    'ENUM_NAME_OVERRIDES': {
        'RoleEnum': 'apps.accounts.models.CustomUser.ROLES',
        'OrgTypeEnum': 'apps.cooperatives.models.Organization.ORG_TYPES',
    },
}

FUBT_SALT = os.getenv('FUBT_SALT', 'fsrp-kenya-default-super-secret-salt-change-in-production')
VAULT_ENCRYPTION_KEY = os.getenv('VAULT_ENCRYPTION_KEY', '4X8j_3kL9mN2pQ5rS7tV1wX3yZ6aB8cD0eF2gH4iJ6k=')
