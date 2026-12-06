from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import OrganizationListView, OrganizationDetailView, AffiliationViewSet, OrganizationMapView

router = DefaultRouter()
router.register('affiliations', AffiliationViewSet, basename='affiliation')

urlpatterns = [
    path('', OrganizationListView.as_view(), name='org-list'),
    path('map/', OrganizationMapView.as_view(), name='org-map'),
    path('<str:org_id>/', OrganizationDetailView.as_view(), name='org-detail'),
    path('', include(router.urls)),
]