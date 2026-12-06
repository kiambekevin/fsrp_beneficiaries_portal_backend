from django.urls import path
from .views import TimelineView, ChainDetailView

urlpatterns = [
    path('timeline/<str:fubt>/', TimelineView.as_view(), name='traceability-timeline'),
    path('chain/<str:fubt>/', ChainDetailView.as_view(), name='traceability-chain'),
]