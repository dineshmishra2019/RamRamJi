from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup, name='signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('chats/', views.chat_list, name='chat_list'),
    path('chat/<int:recipient_id>/', views.chat, name='chat'),
    path('group/create/', views.create_group, name='create_group'),
    path('group/<int:group_id>/', views.group_chat, name='group_chat'),

    path('share/<uuid:token>/', views.public_share_view, name='public_share'),

    # API endpoints for long-polling chat
    path('api/messages/user/<int:recipient_id>/', views.messages_api, name='messages_api'), # Keep old URL for now
    path('api/messages/group/<int:group_id>/', views.group_messages_api, name='group_messages_api'),
    path('api/send-message/', views.send_message_api, name='send_message_api'),
    path('api/share-message/<int:message_id>/', views.generate_share_link, name='generate_share_link'),
]