from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # --- Swagger / OpenAPI Docs ---
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # --- API v1 ---
    path('api/v1/auth/', include('apps.accounts.urls')),
    path('api/v1/vault/', include('apps.identity_vault.urls')),
    path('api/v1/consent/', include('apps.consent_rights.urls')),
    path('api/v1/beneficiaries/', include('apps.beneficiaries.urls')),
    path('api/v1/cooperatives/', include('apps.cooperatives.urls')),
    path('api/v1/interventions/', include('apps.interventions.urls')),
    path('api/v1/agtechs/', include('apps.agtechs.urls')),
    path('api/v1/advisories/', include('apps.advisories.urls')),
    path('api/v1/traceability/', include('apps.traceability.urls')),
    path('api/v1/monitoring/', include('apps.monitoring.urls')),
    path('api/v1/callcenter/', include('apps.callcenter.urls')),
    path('api/v1/analytics/', include('apps.analytics.urls')),
    path('api/v1/reports/', include('apps.reports.urls')),
    path('api/v1/audit/', include('apps.audit.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)