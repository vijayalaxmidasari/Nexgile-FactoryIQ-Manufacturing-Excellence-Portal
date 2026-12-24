"""
Reusable audit logging and notification helpers across all FactoryIQ modules.
"""
from .models import AuditLog, Notification, User


def get_client_ip(request):
    """Extract client IP address from request headers safely."""
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit(
    *,
    actor=None,
    action,
    module,
    summary,
    object_type="",
    object_id="",
    request=None,
):
    """Record an entry in the AuditLog table."""
    if actor is None and request is not None and getattr(request, "user", None) and request.user.is_authenticated:
        actor = request.user
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        module=module,
        object_type=object_type,
        object_id=str(object_id) if object_id != "" else "",
        summary=summary[:255],
        ip_address=get_client_ip(request),
    )


def create_notification(
    *,
    recipient,
    title,
    message,
    category=Notification.Category.SYSTEM,
    severity=Notification.Severity.INFO,
    link_url="",
):
    """Send an in-app notification to a single user."""
    if recipient is None:
        return None
    return Notification.objects.create(
        recipient=recipient,
        title=title[:150],
        message=message,
        category=category,
        severity=severity,
        link_url=link_url[:255],
    )


def notify_roles(
    roles,
    *,
    title,
    message,
    category=Notification.Category.SYSTEM,
    severity=Notification.Severity.INFO,
    link_url="",
    exclude_user_id=None,
):
    """Bulk-send an in-app notification to active users holding any of the given roles."""
    recipients = User.objects.filter(is_active=True, role__in=roles)
    if exclude_user_id is not None:
        recipients = recipients.exclude(pk=exclude_user_id)
    notifications = [
        Notification(
            recipient=user,
            title=title[:150],
            message=message,
            category=category,
            severity=severity,
            link_url=link_url[:255],
        )
        for user in recipients
    ]
    if notifications:
        Notification.objects.bulk_create(notifications)
    return len(notifications)
