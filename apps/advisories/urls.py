from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CampaignViewSet, DeliveryReceiptListView

router = DefaultRouter()
router.register('campaigns', CampaignViewSet, basename='campaign')

urlpatterns = [
    path('receipts/', DeliveryReceiptListView.as_view(), name='receipt-list'),
    path('', include(router.urls)),
]