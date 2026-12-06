from django.urls import path
from .views import RequestReportView, ReportJobListView, DownloadReportView

urlpatterns = [
    path('request/', RequestReportView.as_view(), name='report-request'),
    path('jobs/', ReportJobListView.as_view(), name='report-jobs'),
    path('download/<str:job_id>/', DownloadReportView.as_view(), name='report-download'),
]