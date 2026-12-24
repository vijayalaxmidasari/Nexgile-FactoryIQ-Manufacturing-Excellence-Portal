"""
Models for Module 1: Program / Project Tracking.
"""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Program(models.Model):
    class Phase(models.TextChoices):
        PLANNING = "PLANNING", "Planning"
        DESIGN = "DESIGN", "Design"
        TOOLING = "TOOLING", "Tooling"
        PILOT = "PILOT", "Pilot"
        PRODUCTION = "PRODUCTION", "Production"
        CLOSED = "CLOSED", "Closed"

    class Status(models.TextChoices):
        ON_TRACK = "ON_TRACK", "On Track"
        AT_RISK = "AT_RISK", "At Risk"
        DELAYED = "DELAYED", "Delayed"
        COMPLETED = "COMPLETED", "Completed"
        ON_HOLD = "ON_HOLD", "On Hold"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    customer_name = models.CharField(max_length=150, blank=True)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_programs",
    )
    phase = models.CharField(max_length=20, choices=Phase.choices, default=Phase.PLANNING)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ON_TRACK, db_index=True)
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.MEDIUM)
    start_date = models.DateField()
    target_end_date = models.DateField(db_index=True)
    actual_end_date = models.DateField(null=True, blank=True)
    budget = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    actual_cost = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    progress_pct = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_programs",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "programs"
        ordering = ["-created_at"]

    @property
    def status_badge_class(self):
        return {
            self.Status.ON_TRACK: "text-bg-success",
            self.Status.AT_RISK: "text-bg-warning",
            self.Status.DELAYED: "text-bg-danger",
            self.Status.COMPLETED: "text-bg-primary",
            self.Status.ON_HOLD: "text-bg-secondary",
        }.get(self.status, "text-bg-secondary")

    @property
    def budget_variance(self):
        return self.budget - self.actual_cost

    @property
    def budget_utilization_pct(self):
        if not self.budget or self.budget <= 0:
            return Decimal("0.0")
        return round((self.actual_cost / self.budget) * Decimal("100"), 1)

    @property
    def is_overdue(self):
        return self.status not in (self.Status.COMPLETED, self.Status.ON_HOLD) and self.target_end_date < timezone.localdate()

    def __str__(self):
        return f"{self.code} — {self.name}"


class Milestone(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        MISSED = "MISSED", "Missed"

    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="milestones")
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    due_date = models.DateField(db_index=True)
    completed_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_milestones",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "milestones"
        ordering = ["due_date", "id"]

    @property
    def status_badge_class(self):
        return {
            self.Status.PENDING: "text-bg-secondary",
            self.Status.IN_PROGRESS: "text-bg-primary",
            self.Status.COMPLETED: "text-bg-success",
            self.Status.MISSED: "text-bg-danger",
        }.get(self.status, "text-bg-secondary")

    @property
    def is_overdue(self):
        return self.status != self.Status.COMPLETED and self.due_date < timezone.localdate()

    def __str__(self):
        return f"{self.program.code} · {self.title}"


class ProjectTask(models.Model):
    class Status(models.TextChoices):
        TODO = "TODO", "To Do"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        BLOCKED = "BLOCKED", "Blocked"
        DONE = "DONE", "Done"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="tasks")
    milestone = models.ForeignKey(
        Milestone,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tasks",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TODO, db_index=True)
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.MEDIUM)
    due_date = models.DateField(null=True, blank=True, db_index=True)
    estimated_hours = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("0.00"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "project_tasks"
        ordering = ["due_date", "-id"]

    @property
    def status_badge_class(self):
        return {
            self.Status.TODO: "text-bg-secondary",
            self.Status.IN_PROGRESS: "text-bg-primary",
            self.Status.BLOCKED: "text-bg-danger",
            self.Status.DONE: "text-bg-success",
        }.get(self.status, "text-bg-secondary")

    def __str__(self):
        return f"{self.program.code} · {self.title}"


class ProgramRisk(models.Model):
    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    class Likelihood(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        MITIGATING = "MITIGATING", "Mitigating"
        CLOSED = "CLOSED", "Closed"

    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="risks")
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    mitigation_plan = models.TextField(blank=True)
    severity = models.CharField(max_length=16, choices=Severity.choices, default=Severity.MEDIUM, db_index=True)
    likelihood = models.CharField(max_length=16, choices=Likelihood.choices, default=Likelihood.MEDIUM)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_risks",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN, db_index=True)
    identified_date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "program_risks"
        ordering = ["-identified_date", "-id"]

    @property
    def severity_badge_class(self):
        return {
            self.Severity.LOW: "text-bg-info",
            self.Severity.MEDIUM: "text-bg-warning",
            self.Severity.HIGH: "text-bg-danger",
            self.Severity.CRITICAL: "text-bg-dark",
        }.get(self.severity, "text-bg-secondary")

    def __str__(self):
        return f"{self.program.code} · {self.title}"
