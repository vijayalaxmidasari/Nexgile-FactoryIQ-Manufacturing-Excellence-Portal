"""
Models for Module 2: Production Visibility.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.programs.models import Program


class Plant(models.Model):
    code = models.CharField(max_length=24, unique=True)
    name = models.CharField(max_length=120)
    location = models.CharField(max_length=150, blank=True)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_plants",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "plants"
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} — {self.name}"


class ProductionLine(models.Model):
    class Status(models.TextChoices):
        RUNNING = "RUNNING", "Running"
        IDLE = "IDLE", "Idle"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        OFFLINE = "OFFLINE", "Offline"

    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="lines")
    code = models.CharField(max_length=24, unique=True)
    name = models.CharField(max_length=120)
    line_type = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IDLE, db_index=True)
    target_units_per_hour = models.PositiveIntegerField(default=60)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "production_lines"
        ordering = ["plant__code", "code"]

    @property
    def status_badge_class(self):
        return {
            self.Status.RUNNING: "text-bg-success",
            self.Status.IDLE: "text-bg-warning",
            self.Status.MAINTENANCE: "text-bg-info",
            self.Status.OFFLINE: "text-bg-danger",
        }.get(self.status, "text-bg-secondary")

    def __str__(self):
        return f"{self.code} — {self.name}"


class WorkOrder(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        PAUSED = "PAUSED", "Paused"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        NORMAL = "NORMAL", "Normal"
        HIGH = "HIGH", "High"
        URGENT = "URGENT", "Urgent"

    wo_number = models.CharField(max_length=32, unique=True)
    program = models.ForeignKey(
        Program,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="work_orders",
    )
    line = models.ForeignKey(ProductionLine, on_delete=models.PROTECT, related_name="work_orders")
    product_code = models.CharField(max_length=50)
    product_name = models.CharField(max_length=150)
    planned_qty = models.PositiveIntegerField(default=0)
    completed_qty = models.PositiveIntegerField(default=0)
    scrap_qty = models.PositiveIntegerField(default=0)
    planned_start = models.DateTimeField()
    planned_end = models.DateTimeField()
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED, db_index=True)
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.NORMAL)
    supervisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="supervised_work_orders",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "work_orders"
        ordering = ["-planned_start", "-id"]

    @property
    def completion_pct(self):
        if not self.planned_qty:
            return 0
        return min(100, round((self.completed_qty / self.planned_qty) * 100))

    @property
    def scrap_rate_pct(self):
        total = self.completed_qty + self.scrap_qty
        if not total:
            return Decimal("0.0")
        return round((Decimal(self.scrap_qty) / Decimal(total)) * Decimal("100"), 1)

    @property
    def status_badge_class(self):
        return {
            self.Status.SCHEDULED: "text-bg-secondary",
            self.Status.IN_PROGRESS: "text-bg-primary",
            self.Status.PAUSED: "text-bg-warning",
            self.Status.COMPLETED: "text-bg-success",
            self.Status.CANCELLED: "text-bg-danger",
        }.get(self.status, "text-bg-secondary")

    def __str__(self):
        return f"{self.wo_number} — {self.product_name}"


class ShiftLog(models.Model):
    class Shift(models.TextChoices):
        MORNING = "MORNING", "Morning"
        AFTERNOON = "AFTERNOON", "Afternoon"
        NIGHT = "NIGHT", "Night"

    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name="shift_logs")
    log_date = models.DateField(default=timezone.localdate, db_index=True)
    shift = models.CharField(max_length=16, choices=Shift.choices, default=Shift.MORNING)
    operator_name = models.CharField(max_length=120, blank=True)
    planned_minutes = models.PositiveIntegerField(default=480)
    actual_run_minutes = models.PositiveIntegerField(default=0)
    ideal_cycle_time_sec = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("30.00"))
    good_units = models.PositiveIntegerField(default=0)
    defect_units = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)
    logged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shift_logs",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "shift_logs"
        ordering = ["-log_date", "-id"]

    @property
    def total_units(self):
        return self.good_units + self.defect_units

    def __str__(self):
        return f"{self.work_order.wo_number} | {self.log_date} ({self.get_shift_display()})"


class DowntimeEvent(models.Model):
    class ReasonCategory(models.TextChoices):
        BREAKDOWN = "BREAKDOWN", "Breakdown"
        CHANGEOVER = "CHANGEOVER", "Changeover"
        MATERIAL_SHORTAGE = "MATERIAL_SHORTAGE", "Material Shortage"
        QUALITY_HOLD = "QUALITY_HOLD", "Quality Hold"
        PLANNED_PM = "PLANNED_PM", "Planned PM"
        OTHER = "OTHER", "Other"

    line = models.ForeignKey(ProductionLine, on_delete=models.CASCADE, related_name="downtime_events")
    work_order = models.ForeignKey(
        WorkOrder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="downtime_events",
    )
    reason_category = models.CharField(max_length=24, choices=ReasonCategory.choices, db_index=True)
    description = models.TextField(blank=True)
    started_at = models.DateTimeField(db_index=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=0)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reported_downtimes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "downtime_events"
        ordering = ["-started_at", "-id"]

    def save(self, *args, **kwargs):
        if self.started_at and self.ended_at and self.ended_at > self.started_at:
            self.duration_minutes = int((self.ended_at - self.started_at).total_seconds() // 60)
        super().save(*args, **kwargs)

    @property
    def is_ongoing(self):
        return self.ended_at is None

    def __str__(self):
        return f"{self.line.code} | {self.get_reason_category_display()} ({self.duration_minutes}m)"
