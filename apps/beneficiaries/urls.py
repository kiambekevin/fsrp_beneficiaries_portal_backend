from django.urls import path
from .views import (
    BeneficiaryListView,
    BeneficiaryDetailView,
    RegisterBeneficiaryView,
    BulkUploadBeneficiariesView,
)

urlpatterns = [
    path('', BeneficiaryListView.as_view(), name='beneficiary-list'),
    path('register/', RegisterBeneficiaryView.as_view(), name='beneficiary-register'),
    path('bulk-upload/', BulkUploadBeneficiariesView.as_view(), name='beneficiary-bulk-upload'),
    path('<str:fubt>/', BeneficiaryDetailView.as_view(), name='beneficiary-detail'),
]