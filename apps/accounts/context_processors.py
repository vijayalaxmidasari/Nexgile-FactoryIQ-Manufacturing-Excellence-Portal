"""Context processors for authenticated FactoryIQ templates."""
from .models import Notification


def notification_context(request):
    """Provide unread notification count to the shared topbar."""
    if not request.user.is_authenticated:
        return {"unread_notification_count": 0}
    count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return {"unread_notification_count": count}
