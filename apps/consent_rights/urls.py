from django.urls import path
from .views import ConsentCreateView, DSRCreateView, USSDWebhookView

urlpatterns = [
    path('consent/', ConsentCreateView.as_view(), name='consent-create'),
    path('dsr/', DSRCreateView.as_view(), name='dsr-create'),
    path('ussd/webhook/', USSDWebhookView.as_view(), name='ussd-webhook'),
]