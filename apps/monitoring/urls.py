from django.urls import path
from .views import IndicatorListView, SnapshotListView

urlpatterns = [
    path('indicators/', IndicatorListView.as_view(), name='indicator-list'),
    path('snapshots/', SnapshotListView.as_view(), name='snapshot-list'),
]