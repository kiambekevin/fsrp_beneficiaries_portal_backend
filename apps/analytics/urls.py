from django.urls import path
from .views import SnapshotListView, SnapshotDetailView, MapDataView

urlpatterns = [
    path('snapshots/', SnapshotListView.as_view(), name='snapshot-list'),
    path('snapshots/<str:snapshot_type>/', SnapshotDetailView.as_view(), name='snapshot-detail'),
    path('map/', MapDataView.as_view(), name='map-data'),
]