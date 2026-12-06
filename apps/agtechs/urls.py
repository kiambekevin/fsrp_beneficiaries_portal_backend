from django.urls import path
from .views import PartnerListView, EngagementLogListView, WebhookIngestionView

urlpatterns = [
    path('partners/', PartnerListView.as_view(), name='partner-list'),
    path('engagements/', EngagementLogListView.as_view(), name='engagement-list'),
    path('webhook/<str:partner_id>/', WebhookIngestionView.as_view(), name='agtech-webhook'),
]