"""
Views for authentication, profiles, RBAC user management, notifications, and audit logs.
"""
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_GET, require_POST

from .forms import (
    AdminUserCreateForm,
    AdminUserUpdateForm,
    LoginForm,
    ProfileForm,
    StyledPasswordChangeForm,
)
from .models import AuditLog, Notification, User
from .permissions import role_required
from .services import create_notification, log_audit


class FactoryIQLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        log_audit(
            actor=self.request.user,
            action=AuditLog.Action.LOGIN,
            module="accounts",
            object_type="User",
            object_id=self.request.user.pk,
            summary=f"User '{self.request.user.username}' signed in.",
            request=self.request,
        )
        return response


class FactoryIQLogoutView(LogoutView):
    next_page = reverse_lazy("accounts:login")

    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            log_audit(
                actor=request.user,
                action=AuditLog.Action.LOGOUT,
                module="accounts",
                object_type="User",
                object_id=request.user.pk,
                summary=f"User '{request.user.username}' signed out.",
                request=request,
            )
        return super().post(request, *args, **kwargs)


@login_required
def profile_view(request):
    """Allow the signed-in user to view/edit their profile and change password."""
    profile_form = ProfileForm(instance=request.user, prefix="profile")
    password_form = StyledPasswordChangeForm(user=request.user, prefix="pwd")

    if request.method == "POST":
        form_type = request.POST.get("form_type")
        if form_type == "profile":
            profile_form = ProfileForm(request.POST, instance=request.user, prefix="profile")
            if profile_form.is_valid():
                profile_form.save()
                log_audit(
                    action=AuditLog.Action.UPDATE,
                    module="accounts",
                    object_type="User",
                    object_id=request.user.pk,
                    summary=f"Updated own profile ({request.user.username}).",
                    request=request,
                )
                messages.success(request, "Your profile has been updated.")
                return redirect("accounts:profile")
        elif form_type == "password":
            password_form = StyledPasswordChangeForm(user=request.user, data=request.POST, prefix="pwd")
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                log_audit(
                    action=AuditLog.Action.UPDATE,
                    module="accounts",
                    object_type="User",
                    object_id=request.user.pk,
                    summary=f"Changed password for '{request.user.username}'.",
                    request=request,
                )
                messages.success(request, "Your password has been changed.")
                return redirect("accounts:profile")

    return render(
        request,
        "accounts/profile.html",
        {"profile_form": profile_form, "password_form": password_form},
    )


@role_required(User.Role.ADMIN)
def user_list(request):
    """Admin-only paginated directory of portal users."""
    query = request.GET.get("q", "").strip()
    role_filter = request.GET.get("role", "").strip()
    status_filter = request.GET.get("status", "").strip()

    users_qs = User.objects.all()
    if query:
        users_qs = users_qs.filter(
            Q(username__icontains=query)
            | Q(email__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(department__icontains=query)
        )
    if role_filter:
        users_qs = users_qs.filter(role=role_filter)
    if status_filter == "active":
        users_qs = users_qs.filter(is_active=True)
    elif status_filter == "inactive":
        users_qs = users_qs.filter(is_active=False)

    paginator = Paginator(users_qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "accounts/user_list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "role_filter": role_filter,
            "status_filter": status_filter,
            "roles": User.Role.choices,
        },
    )


@role_required(User.Role.ADMIN)
def user_create(request):
    """Admin-only create new portal user."""
    if request.method == "POST":
        form = AdminUserCreateForm(request.POST)
        if form.is_valid():
            new_user = form.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="accounts",
                object_type="User",
                object_id=new_user.pk,
                summary=f"Created user '{new_user.username}' with role {new_user.get_role_display()}.",
                request=request,
            )
            create_notification(
                recipient=new_user,
                title="Welcome to Nexgile – FactoryIQ",
                message=f"Your account has been created with the role: {new_user.get_role_display()}.",
                category=Notification.Category.SYSTEM,
                severity=Notification.Severity.SUCCESS,
                link_url="/accounts/profile/",
            )
            messages.success(request, f"User '{new_user.username}' created successfully.")
            return redirect("accounts:user_list")
    else:
        form = AdminUserCreateForm()

    return render(
        request,
        "accounts/user_form.html",
        {"form": form, "title": "Add New User", "submit_label": "Create User"},
    )


@role_required(User.Role.ADMIN)
def user_update(request, pk):
    """Admin-only update user details, role, and active status."""
    target_user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = AdminUserUpdateForm(request.POST, instance=target_user)
        if form.is_valid():
            if target_user == request.user and not form.cleaned_data.get("is_active"):
                messages.error(request, "You cannot deactivate your own account.")
                return redirect("accounts:user_update", pk=pk)
            updated_user = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="accounts",
                object_type="User",
                object_id=updated_user.pk,
                summary=f"Updated user '{updated_user.username}' (Role: {updated_user.get_role_display()}, Active: {updated_user.is_active}).",
                request=request,
            )
            messages.success(request, f"User '{updated_user.username}' updated successfully.")
            return redirect("accounts:user_list")
    else:
        form = AdminUserUpdateForm(instance=target_user)

    return render(
        request,
        "accounts/user_form.html",
        {
            "form": form,
            "target_user": target_user,
            "title": f"Edit User — {target_user.username}",
            "submit_label": "Save Changes",
        },
    )


@role_required(User.Role.ADMIN)
@require_POST
def user_delete(request, pk):
    """Admin-only POST delete for a user account."""
    target_user = get_object_or_404(User, pk=pk)
    if target_user == request.user:
        messages.error(request, "You cannot delete your own account.")
        return redirect("accounts:user_list")

    username = target_user.username
    target_user.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="accounts",
        object_type="User",
        object_id=pk,
        summary=f"Deleted user '{username}'.",
        request=request,
    )
    messages.success(request, f"User '{username}' has been deleted.")
    return redirect("accounts:user_list")


@login_required
def notification_list(request):
    """Display the signed-in user's notifications."""
    show_filter = request.GET.get("filter", "all")
    qs = Notification.objects.filter(recipient=request.user)
    if show_filter == "unread":
        qs = qs.filter(is_read=False)

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "accounts/notification_list.html",
        {"page_obj": page_obj, "show_filter": show_filter},
    )


@login_required
@require_POST
def notification_mark_read(request, pk):
    """Mark a single notification belonging to the current user as read."""
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        unread = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return JsonResponse({"ok": True, "unread_count": unread})

    next_url = request.POST.get("next") or ""
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("accounts:notification_list")


@login_required
@require_POST
def notification_mark_all_read(request):
    """Mark all unread notifications for the current user as read."""
    updated = Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"ok": True, "updated": updated, "unread_count": 0})
    messages.success(request, f"Marked {updated} notification(s) as read.")
    return redirect("accounts:notification_list")


@login_required
@require_GET
def notification_summary_api(request):
    """JSON endpoint powering the topbar notification bell badge and dropdown."""
    qs = Notification.objects.filter(recipient=request.user)
    unread_count = qs.filter(is_read=False).count()
    latest = [
        {
            "id": n.pk,
            "title": n.title,
            "message": n.message[:110],
            "category": n.get_category_display(),
            "severity": n.severity,
            "icon_class": n.icon_class,
            "badge_class": n.badge_class,
            "link_url": n.link_url or "/accounts/notifications/",
            "is_read": n.is_read,
            "created_at": n.created_at.strftime("%b %d, %H:%M"),
        }
        for n in qs[:5]
    ]
    return JsonResponse({"unread_count": unread_count, "items": latest})


@role_required(User.Role.ADMIN)
def audit_log_list(request):
    """Admin-only paginated audit trail viewer."""
    module_filter = request.GET.get("module", "").strip()
    action_filter = request.GET.get("action", "").strip()
    query = request.GET.get("q", "").strip()

    logs = AuditLog.objects.select_related("actor").all()
    if module_filter:
        logs = logs.filter(module=module_filter)
    if action_filter:
        logs = logs.filter(action=action_filter)
    if query:
        logs = logs.filter(Q(summary__icontains=query) | Q(actor__username__icontains=query))

    paginator = Paginator(logs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    modules = AuditLog.objects.values_list("module", flat=True).distinct().order_by("module")
    return render(
        request,
        "accounts/audit_log_list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "module_filter": module_filter,
            "action_filter": action_filter,
            "actions": AuditLog.Action.choices,
            "modules": modules,
        },
    )


def custom_403(request, exception=None):
    return render(request, "errors/403.html", status=403)


def custom_404(request, exception=None):
    return render(request, "errors/404.html", status=404)
