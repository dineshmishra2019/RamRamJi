from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    # Use re_path with explicit start/end anchors for robust WebSocket routing.
    re_path(r'^ws/chat/(?P<recipient_id>\d+)/$', consumers.ChatConsumer.as_asgi()),
]