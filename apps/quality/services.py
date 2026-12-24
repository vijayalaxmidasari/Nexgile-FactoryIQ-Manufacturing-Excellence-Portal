"""Quality KPI services (First-Pass Yield, Compliance status)."""
from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone

from .models import ComplianceRecord, QualityInspection


def calculate_fpy(inspections_qs=None):
    """Calculate First-Pass Yield (%) across quality inspections."""
    if inspections_qs is None:
        inspections_qs = QualityInspection.objects.all()
    totals = inspections_qs.aggregate(
        passed=Sum("passed_qty"),
        failed=Sum("failed_qty"),
    )
    passed = totals["passed"] or 0
    failed = totals["failed"] or 0
    total = passed + failed
    if total == 0:
        return 0.0
    return round((passed / total) * 100, 1)


def expiring_compliance_count(days=30):
    today = timezone.localdate()
    return ComplianceRecord.objects.filter(
        status=ComplianceRecord.Status.COMPLIANT,
        expiry_date__gte=today,
        expiry_date__lte=today + timedelta(days=days),
    ).count()
