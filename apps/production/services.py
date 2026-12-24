"""
Production KPI & OEE calculation service.

OEE = Availability × Performance × Quality
- Availability = Run Time / Planned Time
- Performance  = (Ideal Cycle Time × Total Units) / Run Time
- Quality      = Good Units / Total Units
"""
from django.db.models import Sum


def calculate_oee(shift_logs_qs):
    """Calculate aggregate OEE metrics (0–100%) across a ShiftLog queryset."""
    logs = list(
        shift_logs_qs.values(
            "planned_minutes",
            "actual_run_minutes",
            "ideal_cycle_time_sec",
            "good_units",
            "defect_units",
        )
    )
    if not logs:
        return {
            "availability": 0.0,
            "performance": 0.0,
            "quality": 0.0,
            "oee": 0.0,
            "total_good": 0,
            "total_defects": 0,
            "total_run_minutes": 0,
        }

    total_planned_sec = sum(max(0, l["planned_minutes"]) for l in logs) * 60
    total_run_sec = sum(max(0, l["actual_run_minutes"]) for l in logs) * 60
    total_good = sum(max(0, l["good_units"]) for l in logs)
    total_defects = sum(max(0, l["defect_units"]) for l in logs)
    total_units = total_good + total_defects
    ideal_output_sec = sum(
        float(l["ideal_cycle_time_sec"]) * (max(0, l["good_units"]) + max(0, l["defect_units"]))
        for l in logs
    )

    availability = (total_run_sec / total_planned_sec) if total_planned_sec > 0 else 0.0
    performance = (ideal_output_sec / total_run_sec) if total_run_sec > 0 else 0.0
    quality = (total_good / total_units) if total_units > 0 else 0.0

    # Cap individual components at 1.0 (100%) for clean dashboard presentation.
    availability = min(1.0, max(0.0, availability))
    performance = min(1.0, max(0.0, performance))
    quality = min(1.0, max(0.0, quality))
    oee = availability * performance * quality

    return {
        "availability": round(availability * 100, 1),
        "performance": round(performance * 100, 1),
        "quality": round(quality * 100, 1),
        "oee": round(oee * 100, 1),
        "total_good": total_good,
        "total_defects": total_defects,
        "total_run_minutes": total_run_sec // 60,
    }


def downtime_by_reason(downtime_qs):
    """Aggregate total downtime minutes grouped by reason category."""
    return list(
        downtime_qs.values("reason_category")
        .annotate(total_minutes=Sum("duration_minutes"))
        .order_by("-total_minutes")
    )
