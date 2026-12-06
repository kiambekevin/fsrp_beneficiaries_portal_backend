from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    InterventionTypeListView, ProgramViewSet, DeliveryEventListView,
    DeliveryEventDetailView, ReviewFlagListView
)

router = DefaultRouter()
router.register('programs', ProgramViewSet, basename='program')

urlpatterns = [
    path('types/', InterventionTypeListView.as_view(), name='intervention-types'),
    path('events/', DeliveryEventListView.as_view(), name='delivery-events'),
    path('events/<uuid:pk>/', DeliveryEventDetailView.as_view(), name='delivery-event-detail'),
    path('review-flags/', ReviewFlagListView.as_view(), name='review-flags'),
    path('', include(router.urls)),
]