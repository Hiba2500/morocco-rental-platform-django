from .models import Message, Dialog
from django.db.models import Q

def unread_messages_count(request):
    if request.user.is_authenticated:
        # Determine if the user is a 'Propriétaire'
        is_proprietaire_user = request.user.groups.filter(name='Propriétaire').exists()

        # Get dialogs where the user is either the owner or the opponent
        user_dialogs = Dialog.objects.filter(Q(owner=request.user) | Q(opponent=request.user))

        # Count unread messages (sent by the other user)
        count = Message.objects.filter(
            dialog__in=user_dialogs, 
            is_read=False
        ).exclude(sender=request.user).count()
        
        return {'unread_messages_count': count, 'is_proprietaire': is_proprietaire_user}
    return {'unread_messages_count': 0, 'is_proprietaire': False} 