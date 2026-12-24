"""Bootstrap 5 forms for Program / Project Tracking."""
from django import forms

from apps.accounts.forms import BootstrapFormMixin

from .models import Milestone, Program, ProgramRisk, ProjectTask


class ProgramForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Program
        fields = [
            "code",
            "name",
            "customer_name",
            "manager",
            "phase",
            "status",
            "priority",
            "start_date",
            "target_end_date",
            "actual_end_date",
            "budget",
            "actual_cost",
            "progress_pct",
            "description",
        ]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "target_end_date": forms.DateInput(attrs={"type": "date"}),
            "actual_end_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class MilestoneForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Milestone
        fields = ["title", "owner", "due_date", "completed_date", "status", "description"]
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "completed_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class ProjectTaskForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProjectTask
        fields = [
            "title",
            "milestone",
            "assignee",
            "status",
            "priority",
            "due_date",
            "estimated_hours",
            "description",
        ]
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, program=None, **kwargs):
        super().__init__(*args, **kwargs)
        if program is not None:
            self.fields["milestone"].queryset = program.milestones.all()
        self._apply_bootstrap()


class ProgramRiskForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProgramRisk
        fields = [
            "title",
            "severity",
            "likelihood",
            "status",
            "owner",
            "identified_date",
            "description",
            "mitigation_plan",
        ]
        widgets = {
            "identified_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 2}),
            "mitigation_plan": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
