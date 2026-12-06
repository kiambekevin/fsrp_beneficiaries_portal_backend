from django.urls import path
from .views import TokenizeIdentityView, RetrieveIdentityView, RedactIdentityView

urlpatterns = [
    path('tokenize/', TokenizeIdentityView.as_view(), name='vault-tokenize'),
    path('lookup/<str:fubt>/', RetrieveIdentityView.as_view(), name='vault-lookup'),
    path('redact/<str:fubt>/', RedactIdentityView.as_view(), name='vault-redact'),
]