"""Bootstrap 5 forms for Quality Management & Compliance."""
from django import forms

from apps.accounts.forms import BootstrapFormMixin

from .models import CAPAAction, ComplianceRecord, NonConformance, QualityInspection


class QualityInspectionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = QualityInspection
        fields = [
            "inspection_code",
            "work_order",
            "inspection_type",
            "sample_size",
            "passed_qty",
            "failed_qty",
            "result",
            "inspector",
            "inspected_at",
            "notes",
        ]
        widgets = {
            "inspected_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["inspected_at"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]
        self._apply_bootstrap()


class NonConformanceForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = NonConformance
        fields = [
            "ncr_number",
            "inspection",
            "work_order",
            "title",
            "severity",
            "status",
            "assigned_to",
            "description",
            "root_cause",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2}),
            "root_cause": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class CAPAActionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CAPAAction
        fields = [
            "capa_number",
            "action_type",
            "owner",
            "due_date",
            "completed_date",
            "status",
            "description",
            "verification_notes",
        ]
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "completed_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 2}),
            "verification_notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class ComplianceRecordForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ComplianceRecord
        fields = [
            "standard_name",
            "certificate_number",
            "audit_date",
            "expiry_date",
            "auditor_name",
            "status",
            "notes",
        ]
        widgets = {
            "audit_date": forms.DateInput(attrs={"type": "date"}),
            "expiry_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
