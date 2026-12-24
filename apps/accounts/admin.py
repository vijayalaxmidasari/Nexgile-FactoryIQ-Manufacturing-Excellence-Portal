from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import AuditLog, Notification, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "department", "is_active")
    list_filter = ("role", "is_active", "is_staff", "department")
    search_fields = ("username", "email", "first_name", "last_name", "department")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("FactoryIQ Role & Profile", {"fields": ("role", "department", "job_title", "phone")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("FactoryIQ Role & Profile", {"fields": ("email", "role", "department", "job_title", "phone")}),
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "recipient", "category", "severity", "is_read", "created_at")
    list_filter = ("category", "severity", "is_read")
    search_fields = ("title", "message", "recipient__username")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "module", "object_type", "summary", "ip_address")
    list_filter = ("action", "module")
    search_fields = ("summary", "actor__username", "object_type", "object_id")
    readonly_fields = ("created_at", "actor", "action", "module", "object_type", "object_id", "summary", "ip_address")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
