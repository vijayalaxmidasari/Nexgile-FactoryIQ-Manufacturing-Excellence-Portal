"""Bootstrap 5 forms for Production Visibility."""
from django import forms

from apps.accounts.forms import BootstrapFormMixin

from .models import DowntimeEvent, Plant, ProductionLine, ShiftLog, WorkOrder


class PlantForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Plant
        fields = ["code", "name", "location", "manager", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class ProductionLineForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProductionLine
        fields = ["plant", "code", "name", "line_type", "status", "target_units_per_hour", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class WorkOrderForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = WorkOrder
        fields = [
            "wo_number",
            "program",
            "line",
            "product_code",
            "product_name",
            "planned_qty",
            "completed_qty",
            "scrap_qty",
            "planned_start",
            "planned_end",
            "actual_start",
            "actual_end",
            "status",
            "priority",
            "supervisor",
            "notes",
        ]
        widgets = {
            "planned_start": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "planned_end": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "actual_start": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "actual_end": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("planned_start", "planned_end", "actual_start", "actual_end"):
            self.fields[name].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]
        self._apply_bootstrap()


class ShiftLogForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ShiftLog
        fields = [
            "log_date",
            "shift",
            "operator_name",
            "planned_minutes",
            "actual_run_minutes",
            "ideal_cycle_time_sec",
            "good_units",
            "defect_units",
            "notes",
        ]
        widgets = {
            "log_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class DowntimeEventForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = DowntimeEvent
        fields = ["line", "work_order", "reason_category", "started_at", "ended_at", "duration_minutes", "description"]
        widgets = {
            "started_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "ended_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("started_at", "ended_at"):
            self.fields[name].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]
        self._apply_bootstrap()
