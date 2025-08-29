from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import Message, Group
from .forms import GroupCreationForm
from django.db.models import Q, Count
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
import json
import time
import mimetypes
import uuid
from datetime import datetime, timezone as dt_timezone

def home(request):
    if request.user.is_authenticated:
        return redirect('chat_list')
    return render(request, 'home.html')

def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})

def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('chat_list')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

@login_required
def user_logout(request):
    logout(request)
    return redirect('home')

def _get_conversations(current_user):
    """
    Helper to get all conversations (one-to-one and group) for a user,
    annotated with last message
    and unread count.
    """
    conversations = []

    # Get one-to-one conversations
    contacts = User.objects.exclude(id=current_user.id)
    for contact in contacts:
        last_message = Message.objects.filter(
            (Q(sender=current_user, recipient=contact) | 
             Q(sender=contact, recipient=current_user))
        ).order_by('-timestamp').first()
        
        # Only add contacts with whom a chat has been initiated
        if last_message:
            unread_count = Message.objects.filter(
                sender=contact, recipient=current_user
            ).exclude(read_by=current_user).count()

            conversations.append({
                'type': 'user',
                'obj': contact,
                'last_message': last_message,
                'unread_count': unread_count
            })

    # Get group conversations
    groups = current_user.chat_groups.all()
    for group in groups:
        last_message = group.messages.order_by('-timestamp').first()
        unread_count = group.messages.exclude(read_by=current_user).count()
        
        conversations.append({
            'type': 'group',
            'obj': group,
            'last_message': last_message,
            'unread_count': unread_count
        })

    def sort_key(convo):
        if convo['last_message']:
            return convo['last_message'].timestamp
        # Use a very old, timezone-aware datetime for conversations with no messages
        return datetime(1, 1, 1, tzinfo=dt_timezone.utc)

    sorted_conversations = sorted(
        conversations, 
        key=sort_key,
        reverse=True
    )
    return sorted_conversations

@login_required
def chat_list(request):
    conversations = _get_conversations(request.user)
    return render(request, 'chat_list.html', {'conversations': conversations})

@login_required
def chat(request, recipient_id):
    recipient = get_object_or_404(User, id=recipient_id)
    messages = Message.objects.filter(
        (Q(sender=request.user, recipient=recipient)) |
        (Q(sender=recipient, recipient=request.user))
    ).prefetch_related('read_by').order_by('timestamp')
    last_msg_timestamp = messages.last().timestamp.isoformat() if messages else None
    conversations = _get_conversations(request.user)
    return render(request, 'chat.html', {
        'recipient': recipient, 
        'messages': messages, 
        'conversations': conversations,
        'last_msg_timestamp': last_msg_timestamp
    })

@login_required
def create_group(request):
    if request.method == 'POST':
        form = GroupCreationForm(request.POST)
        if form.is_valid():
            group = form.save(commit=False)
            group.creator = request.user
            group.save()
            form.save_m2m()
            group.members.add(request.user) # Ensure creator is a member
            return redirect('group_chat', group_id=group.id)
    else:
        form = GroupCreationForm()
        form.fields['members'].queryset = User.objects.exclude(id=request.user.id)
    return render(request, 'create_group.html', {'form': form})

@login_required
def group_chat(request, group_id):
    group = get_object_or_404(Group, id=group_id)
    if request.user not in group.members.all():
        return redirect('chat_list')
    
    messages = group.messages.all().order_by('timestamp')
    last_msg_timestamp = messages.last().timestamp.isoformat() if messages else None
    conversations = _get_conversations(request.user)

    return render(request, 'group_chat.html', {
        'group': group,
        'messages': messages,
        'conversations': conversations,
        'last_msg_timestamp': last_msg_timestamp
    })

@login_required
@require_POST
def send_message_api(request):
    try:
        content = request.POST.get('content', '')
        recipient_id = request.POST.get('recipient_id')
        group_id = request.POST.get('group_id')
        file = request.FILES.get('file')

        if (not recipient_id and not group_id) or (not content.strip() and not file):
            return JsonResponse({'status': 'error', 'message': 'Message cannot be empty.'}, status=400)

        message_data = {
            'sender': request.user,
            'content': content,
            'file': file
        }
        
        if recipient_id:
            recipient = get_object_or_404(User, id=recipient_id)
            message_data['recipient'] = recipient
        elif group_id:
            group = get_object_or_404(Group, id=group_id)
            if request.user not in group.members.all():
                return JsonResponse({'status': 'error', 'message': 'Not a member'}, status=403)
            message_data['group'] = group
        else:
            return JsonResponse({'status': 'error', 'message': 'No recipient or group'}, status=400)

        message = Message.objects.create(**message_data)
        message.read_by.add(request.user)

        return JsonResponse({'status': 'ok'})
    except Exception as e:
        print(f"Error in send_message_api: {e}") # Basic logging
        return JsonResponse({'status': 'error', 'message': 'An internal error occurred.'}, status=500)

@login_required
def messages_api(request, recipient_id):
    last_timestamp_str = request.GET.get('last_timestamp')
    recipient = get_object_or_404(User, id=recipient_id)

    # Mark messages from the recipient as read by the current user.
    unread_messages = Message.objects.filter(sender=recipient, recipient=request.user).exclude(read_by=request.user)
    for msg in unread_messages:
        msg.read_by.add(request.user)

    # Parse timestamp once, before the loop, for efficiency.
    last_timestamp = None
    if last_timestamp_str:
        try:
            # Sanitize and parse the timestamp from the client
            last_timestamp = datetime.fromisoformat(last_timestamp_str.replace('Z', '+00:00'))
        except ValueError:
            # If the timestamp format from the client is invalid, return an error.
            return JsonResponse({'error': 'Invalid timestamp format.'}, status=400)

    # Long-polling loop: hold the connection for up to ~20 seconds waiting for new messages.
    for _ in range(20):
        base_query = Message.objects.filter(
            (Q(sender=request.user, recipient=recipient) | Q(sender=recipient, recipient=request.user))
        )
        
        new_messages_q = Q(pk__in=[]) # Represents an empty query
        if last_timestamp:
            new_messages_q = Q(timestamp__gt=last_timestamp)
        
        # Also get messages sent by the user that have been read by the recipient.
        read_receipts_q = Q(sender=request.user, recipient=recipient, read_by=recipient)

        updated_messages_query = base_query.filter(new_messages_q | read_receipts_q).distinct().prefetch_related('read_by')

        messages = []
        for msg in updated_messages_query.order_by('timestamp'):
            messages.append({
                'id': msg.id,
                'sender_id': msg.sender_id,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'is_read': msg.recipient in msg.read_by.all(),
                'file_url': msg.file.url if msg.file else None,
                'file_type': mimetypes.guess_type(msg.file.name)[0] if msg.file else None,
            })

        if messages:
            return JsonResponse({'messages': messages})

        time.sleep(1) # Wait 1 second before checking again.

    return JsonResponse({'messages': []})

@login_required
def group_messages_api(request, group_id):
    group = get_object_or_404(Group, id=group_id)
    if request.user not in group.members.all():
        return JsonResponse({'error': 'Not a member'}, status=403)

    last_timestamp_str = request.GET.get('last_timestamp')

    # Mark messages in this group as read by the current user
    unread_messages = group.messages.exclude(read_by=request.user)
    for msg in unread_messages:
        msg.read_by.add(request.user)

    last_timestamp = None
    if last_timestamp_str:
        try:
            last_timestamp = datetime.fromisoformat(last_timestamp_str.replace('Z', '+00:00'))
        except ValueError:
            return JsonResponse({'error': 'Invalid timestamp format.'}, status=400)

    for _ in range(20):
        messages_query = group.messages.all()
        if last_timestamp:
            messages_query = messages_query.filter(timestamp__gt=last_timestamp).select_related('sender')

        messages = []
        for msg in messages_query.order_by('timestamp'):
            messages.append({
                'id': msg.id,
                'sender_id': msg.sender_id,
                'sender_username': msg.sender.username,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'file_url': msg.file.url if msg.file else None,
                'file_type': mimetypes.guess_type(msg.file.name)[0] if msg.file else None,
            })

        if messages:
            return JsonResponse({'messages': messages})

        time.sleep(1)
    
    return JsonResponse({'messages': []})

@login_required
@require_POST
def generate_share_link(request, message_id):
    message = get_object_or_404(Message, id=message_id)

    is_member = False
    if message.group and request.user in message.group.members.all():
        is_member = True
    elif message.recipient and (request.user == message.sender or request.user == message.recipient):
        is_member = True

    if not is_member or not message.file:
        return JsonResponse({'error': 'Permission denied or no file to share.'}, status=403)

    if not message.share_token:
        message.share_token = uuid.uuid4()
        message.save(update_fields=['share_token'])

    share_url = request.build_absolute_uri(reverse('public_share', kwargs={'token': message.share_token}))
    return JsonResponse({'share_url': share_url})

def public_share_view(request, token):
    message = get_object_or_404(Message, share_token=token, file__isnull=False)
    file_type, _ = mimetypes.guess_type(message.file.name)
    return render(request, 'public_share.html', {
        'message': message,
        'file_type': file_type or 'application/octet-stream',
    })