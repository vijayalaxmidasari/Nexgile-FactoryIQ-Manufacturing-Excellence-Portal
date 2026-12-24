"""
Custom User (7 roles), Notification, and AuditLog models for FactoryIQ.
"""
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom portal user with role-based access control."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        PROJECT_MANAGER = "PROJECT_MANAGER", "Project Manager"
        PRODUCTION_MANAGER = "PRODUCTION_MANAGER", "Production Manager"
        QUALITY_MANAGER = "QUALITY_MANAGER", "Quality Manager"
        SUPPLY_CHAIN_MANAGER = "SUPPLY_CHAIN_MANAGER", "Supply Chain Manager"
        SERVICE_MANAGER = "SERVICE_MANAGER", "Service Manager"
        EMPLOYEE = "EMPLOYEE", "Employee"

    email = models.EmailField("email address", unique=True)
    role = models.CharField(
        max_length=32,
        choices=Role.choices,
        default=Role.EMPLOYEE,
        db_index=True,
    )
    department = models.CharField(max_length=100, blank=True)
    job_title = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "users"
        ordering = ["username"]
        verbose_name = "User"
        verbose_name_plural = "Users"

    def save(self, *args, **kwargs):
        # Ensure superusers created via CLI automatically hold the Admin portal role.
        if self.is_superuser and not self.pk and self.role == self.Role.EMPLOYEE:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_portal_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def initials(self):
        first = (self.first_name or "")[:1]
        last = (self.last_name or "")[:1]
        combined = (first + last).upper()
        return combined or (self.username[:2].upper() if self.username else "U")

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    def has_role(self, *roles):
        if self.is_superuser:
            return True
        return self.role in roles

    def __str__(self):
        return f"{self.display_name} ({self.get_role_display()})"


class Notification(models.Model):
    """In-app notification delivered to a portal user."""

    class Category(models.TextChoices):
        SYSTEM = "SYSTEM", "System"
        PROGRAM = "PROGRAM", "Program"
        PRODUCTION = "PRODUCTION", "Production"
        QUALITY = "QUALITY", "Quality"
        SUPPLY_CHAIN = "SUPPLY_CHAIN", "Supply Chain"
        AFTER_SALES = "AFTER_SALES", "After-Sales"
        COLLABORATION = "COLLABORATION", "Collaboration"

    class Severity(models.TextChoices):
        INFO = "INFO", "Info"
        SUCCESS = "SUCCESS", "Success"
        WARNING = "WARNING", "Warning"
        CRITICAL = "CRITICAL", "Critical"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    category = models.CharField(
        max_length=24,
        choices=Category.choices,
        default=Category.SYSTEM,
        db_index=True,
    )
    severity = models.CharField(
        max_length=16,
        choices=Severity.choices,
        default=Severity.INFO,
    )
    link_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"]),
        ]

    @property
    def badge_class(self):
        return {
            self.Severity.INFO: "text-bg-primary",
            self.Severity.SUCCESS: "text-bg-success",
            self.Severity.WARNING: "text-bg-warning",
            self.Severity.CRITICAL: "text-bg-danger",
        }.get(self.severity, "text-bg-secondary")

    @property
    def icon_class(self):
        return {
            self.Category.SYSTEM: "bi-gear",
            self.Category.PROGRAM: "bi-kanban",
            self.Category.PRODUCTION: "bi-cpu",
            self.Category.QUALITY: "bi-shield-check",
            self.Category.SUPPLY_CHAIN: "bi-truck",
            self.Category.AFTER_SALES: "bi-headset",
            self.Category.COLLABORATION: "bi-folder2-open",
        }.get(self.category, "bi-bell")

    def __str__(self):
        return f"[{self.severity}] {self.title} -> {self.recipient.username}"


class AuditLog(models.Model):
    """Immutable audit trail for security and operational events."""

    class Action(models.TextChoices):
        CREATE = "CREATE", "Create"
        UPDATE = "UPDATE", "Update"
        DELETE = "DELETE", "Delete"
        STATUS_CHANGE = "STATUS_CHANGE", "Status Change"
        EXPORT = "EXPORT", "Export"
        LOGIN = "LOGIN", "Login"
        LOGOUT = "LOGOUT", "Logout"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=20, choices=Action.choices, db_index=True)
    module = models.CharField(max_length=40, db_index=True)
    object_type = models.CharField(max_length=60, blank=True)
    object_id = models.CharField(max_length=64, blank=True)
    summary = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "audit_logs"
        ordering = ["-created_at"]

    def __str__(self):
        actor_name = self.actor.username if self.actor else "System"
        return f"{self.created_at:%Y-%m-%d %H:%M} | {actor_name} | {self.action} | {self.module}"
