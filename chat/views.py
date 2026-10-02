import os
from pathlib import Path
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth import get_user_model
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import Message

User = get_user_model()

@login_required
def get_chat_history(request, contact_id):
    contact = get_object_or_404(User, id=contact_id)
    
    # Query all messages between current user and the selected contact
    messages = Message.objects.filter(
        Q(sender=request.user, recipient=contact) | 
        Q(sender=contact, recipient=request.user)
    ).order_by('timestamp')
    
    message_list = []
    for msg in messages:
        local_time = timezone.localtime(msg.timestamp)
        time_str = local_time.strftime("%I:%M %p")
        
        # Determine sender display name
        if msg.sender.id == request.user.id:
            sender_display = "Client" if getattr(request.user, 'role', '') == "client" else "Me"
        else:
            if getattr(msg.sender, 'role', '') == "client":
                sender_display = f"{msg.sender.first_name} {msg.sender.last_name}".strip() or msg.sender.username
            else:
                sender_display = f"{msg.sender.first_name} {msg.sender.last_name}".strip() or msg.sender.username
            
        file_url = msg.file.url if msg.file else None
        file_name = Path(msg.file.name).name if msg.file else None

        message_list.append({
            'sender_id': msg.sender.id,
            'sender_username': msg.sender.username,
            'sender_display': sender_display,
            'sender_role': getattr(msg.sender, 'role', ''),
            'content': msg.content,
            'time': time_str,
            'file_url': file_url,
            'file_name': file_name
        })
        
    return JsonResponse({
        'status': 'success',
        'messages': message_list
    })


@login_required
def upload_attachment(request):
    if request.method == 'POST' and request.FILES.get('file'):
        recipient_id = request.POST.get('recipient_id')
        file_obj = request.FILES.get('file')
        
        if not recipient_id:
            return JsonResponse({'status': 'error', 'message': 'No recipient specified.'}, status=400)
            
        recipient = get_object_or_404(User, id=recipient_id)
        
        # Save message with file
        msg_obj = Message.objects.create(
            sender=request.user,
            recipient=recipient,
            content=file_obj.name,
            file=file_obj
        )
        
        # Get timestamp
        local_time = timezone.localtime(msg_obj.timestamp)
        time_str = local_time.strftime("%I:%M %p")
        file_name = Path(msg_obj.file.name).name
        file_url = msg_obj.file.url
        
        # Broadcast message via Channels
        channel_layer = get_channel_layer()
        payload = {
            'type': 'chat_message',
            'message': msg_obj.content,
            'sender_id': request.user.id,
            'sender_username': request.user.username,
            'sender_role': getattr(request.user, 'role', ''),
            'recipient_id': recipient.id,
            'time': time_str,
            'file_url': file_url,
            'file_name': file_name
        }
        
        # Send to both sender and recipient groups
        async_to_sync(channel_layer.group_send)(f'user_{request.user.id}', payload)
        async_to_sync(channel_layer.group_send)(f'user_{recipient.id}', payload)
        
        return JsonResponse({
            'status': 'success',
            'message': {
                'sender_id': request.user.id,
                'sender_username': request.user.username,
                'content': msg_obj.content,
                'file_url': file_url,
                'file_name': file_name,
                'time': time_str
            }
        })
        
    return JsonResponse({'status': 'error', 'message': 'Invalid request.'}, status=400)

