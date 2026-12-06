from django.urls import path
from .views import AuditLogListView, IncidentListView, RetentionPolicyListView

urlpatterns = [
    path('logs/', AuditLogListView.as_view(), name='audit-logs'),
    path('incidents/', IncidentListView.as_view(), name='incidents'),
    path('retention/', RetentionPolicyListView.as_view(), name='retention-policies'),
]