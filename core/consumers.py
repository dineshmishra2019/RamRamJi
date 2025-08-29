import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Message
from django.contrib.auth.models import User

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        try:
            self.recipient_id = self.scope['url_route']['kwargs']['recipient_id']
            self.user = self.scope['user']

            # 1. Reject unauthenticated users
            if not self.user.is_authenticated:
                await self.close(code=4001)
                return

            # 2. Prevent users from chatting with themselves
            if self.user.id == int(self.recipient_id):
                await self.close(code=4002)
                return

            # 3. Validate recipient exists before proceeding
            self.recipient = await self.get_recipient_user(self.recipient_id)
            if not self.recipient:
                await self.close(code=4003)
                return

            self.room_group_name = self.get_room_name(self.user.id, self.recipient.id)

            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            await self.accept()

            # Mark messages as read when user connects
            await self.mark_messages_as_read()
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'messages_read',
                    'sender_id': self.user.id,
                }
            )
        except Exception as e:
            # Log any exception during connection and close gracefully
            print(f"ERROR in ChatConsumer connect: {e}")
            await self.close()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        try:
            text_data_json = json.loads(text_data)
            # Check for the message type
            message_type = text_data_json.get('type')

            if message_type == 'chat_message':
                message = text_data_json.get('message')

                if not message or not message.strip():
                    return  # Ignore empty messages

                saved_message = await self.save_message(message)

                # Send a more robust payload to the group
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'chat_message',
                        'message': message,
                        'sender_id': self.user.id,
                        'sender_username': self.user.username,
                        'timestamp': saved_message.timestamp.isoformat(),
                        'message_id': saved_message.id
                    }
                )
        except json.JSONDecodeError:
            # Handle cases where the client sends malformed JSON
            pass

    async def chat_message(self, event):
        # Unpack the new payload and send to the WebSocket
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message_id': event['message_id'],
            'message': event['message'],
            'sender_id': event['sender_id'],
            'sender_username': event['sender_username'],
            'timestamp': event['timestamp']
        }))

    async def messages_read(self, event):
        # Send message to WebSocket to confirm messages were read
        await self.send(text_data=json.dumps({
            'type': 'messages_read',
            'sender_id': event['sender_id']
        }))

    def get_room_name(self, user1_id, user2_id):
        return f"chat_{min(user1_id, user2_id)}_{max(user1_id, user2_id)}"

    @database_sync_to_async
    def save_message(self, message):
        msg = Message.objects.create(
            sender=self.user,
            recipient=self.recipient,
            content=message
        )
        return msg

    @database_sync_to_async
    def get_recipient_user(self, user_id):
        try:
            return User.objects.get(id=user_id)
        except User.DoesNotExist:
            return None

    @database_sync_to_async
    def mark_messages_as_read(self):
        Message.objects.filter(
            sender=self.recipient,
            recipient=self.user,
            is_read=False
        ).update(is_read=True)