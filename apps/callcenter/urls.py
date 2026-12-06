from django.urls import path
from .views import InteractionListView, LogCallWebhookView, QueueListView

urlpatterns = [
    path('interactions/', InteractionListView.as_view(), name='interaction-list'),
    path('webhook/', LogCallWebhookView.as_view(), name='call-webhook'),
    path('queue/', QueueListView.as_view(), name='callback-queue'),
]