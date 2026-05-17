"""navettes/routing.py"""
from django.urls import path
from . import consumers

websocket_urlpatterns = [
    path('ws/navettes/', consumers.NavetteConsumer.as_asgi()),
]
