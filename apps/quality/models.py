"""
Models for Module 3: Quality Management & Compliance.
"""
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.production.models import WorkOrder


class QualityInspection(models.Model):
    class InspectionType(models.TextChoices):
        INCOMING = "INCOMING", "Incoming"
        IN_PROCESS = "IN_PROCESS", "In-Process"
        FINAL = "FINAL", "Final"
        AUDIT = "AUDIT", "Audit"

    class Result(models.TextChoices):
        PASS = "PASS", "Pass"
        FAIL = "FAIL", "Fail"
        CONDITIONAL = "CONDITIONAL", "Conditional"

    inspection_code = models.CharField(max_length=32, unique=True)
    work_order = models.ForeignKey(
        WorkOrder,
        on_delete=models.CASCADE,
        related_name="quality_inspections",
    )
    inspection_type = models.CharField(max_length=20, choices=InspectionType.choices, default=InspectionType.IN_PROCESS)
    sample_size = models.PositiveIntegerField(default=1)
    passed_qty = models.PositiveIntegerField(default=0)
    failed_qty = models.PositiveIntegerField(default=0)
    result = models.CharField(max_length=16, choices=Result.choices, default=Result.PASS, db_index=True)
    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inspections_conducted",
    )
    inspected_at = models.DateTimeField(default=timezone.now, db_index=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "quality_inspections"
        ordering = ["-inspected_at", "-id"]

    @property
    def result_badge_class(self):
        return {
            self.Result.PASS: "text-bg-success",
            self.Result.FAIL: "text-bg-danger",
            self.Result.CONDITIONAL: "text-bg-warning",
        }.get(self.result, "text-bg-secondary")

    def __str__(self):
        return f"{self.inspection_code} — {self.work_order.wo_number} ({self.get_result_display()})"


class NonConformance(models.Model):
    class Severity(models.TextChoices):
        MINOR = "MINOR", "Minor"
        MAJOR = "MAJOR", "Major"
        CRITICAL = "CRITICAL", "Critical"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        CONTAINED = "CONTAINED", "Contained"
        INVESTIGATING = "INVESTIGATING", "Investigating"
        CLOSED = "CLOSED", "Closed"

    ncr_number = models.CharField(max_length=32, unique=True)
    inspection = models.ForeignKey(
        QualityInspection,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ncrs",
    )
    work_order = models.ForeignKey(
        WorkOrder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ncrs",
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    root_cause = models.TextField(blank=True)
    severity = models.CharField(max_length=16, choices=Severity.choices, default=Severity.MINOR, db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN, db_index=True)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reported_ncrs",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_ncrs",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "non_conformances"
        ordering = ["-created_at", "-id"]

    def save(self, *args, **kwargs):
        if self.status == self.Status.CLOSED and not self.closed_at:
            self.closed_at = timezone.now()
        elif self.status != self.Status.CLOSED:
            self.closed_at = None
        super().save(*args, **kwargs)

    @property
    def severity_badge_class(self):
        return {
            self.Severity.MINOR: "text-bg-info",
            self.Severity.MAJOR: "text-bg-warning",
            self.Severity.CRITICAL: "text-bg-danger",
        }.get(self.severity, "text-bg-secondary")

    @property
    def status_badge_class(self):
        return {
            self.Status.OPEN: "text-bg-danger",
            self.Status.CONTAINED: "text-bg-warning",
            self.Status.INVESTIGATING: "text-bg-primary",
            self.Status.CLOSED: "text-bg-success",
        }.get(self.status, "text-bg-secondary")

    def __str__(self):
        return f"{self.ncr_number} — {self.title}"


class CAPAAction(models.Model):
    class ActionType(models.TextChoices):
        CORRECTIVE = "CORRECTIVE", "Corrective"
        PREVENTIVE = "PREVENTIVE", "Preventive"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        VERIFIED = "VERIFIED", "Verified"
        CLOSED = "CLOSED", "Closed"

    capa_number = models.CharField(max_length=32, unique=True)
    ncr = models.ForeignKey(NonConformance, on_delete=models.CASCADE, related_name="capa_actions")
    action_type = models.CharField(max_length=16, choices=ActionType.choices, default=ActionType.CORRECTIVE)
    description = models.TextField()
    verification_notes = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_capas",
    )
    due_date = models.DateField(db_index=True)
    completed_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "capa_actions"
        ordering = ["due_date", "-id"]

    @property
    def is_overdue(self):
        return self.status not in (self.Status.VERIFIED, self.Status.CLOSED) and self.due_date < timezone.localdate()

    @property
    def status_badge_class(self):
        return {
            self.Status.OPEN: "text-bg-secondary",
            self.Status.IN_PROGRESS: "text-bg-primary",
            self.Status.VERIFIED: "text-bg-info",
            self.Status.CLOSED: "text-bg-success",
        }.get(self.status, "text-bg-secondary")

    def __str__(self):
        return f"{self.capa_number} ({self.ncr.ncr_number})"


class ComplianceRecord(models.Model):
    class Status(models.TextChoices):
        COMPLIANT = "COMPLIANT", "Compliant"
        PENDING_AUDIT = "PENDING_AUDIT", "Pending Audit"
        NON_COMPLIANT = "NON_COMPLIANT", "Non-Compliant"
        EXPIRED = "EXPIRED", "Expired"

    standard_name = models.CharField(max_length=120)
    certificate_number = models.CharField(max_length=64, blank=True)
    audit_date = models.DateField()
    expiry_date = models.DateField(db_index=True)
    auditor_name = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.COMPLIANT, db_index=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "compliance_records"
        ordering = ["expiry_date", "standard_name"]

    @property
    def is_expiring_soon(self):
        today = timezone.localdate()
        return self.status == self.Status.COMPLIANT and today <= self.expiry_date <= today + timedelta(days=30)

    @property
    def status_badge_class(self):
        return {
            self.Status.COMPLIANT: "text-bg-success",
            self.Status.PENDING_AUDIT: "text-bg-warning",
            self.Status.NON_COMPLIANT: "text-bg-danger",
            self.Status.EXPIRED: "text-bg-dark",
        }.get(self.status, "text-bg-secondary")

    def __str__(self):
        return f"{self.standard_name} ({self.get_status_display()})"
