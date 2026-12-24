from django.contrib import admin

from .models import Milestone, Program, ProgramRisk, ProjectTask


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "customer_name", "phase", "status", "progress_pct", "manager", "target_end_date")
    list_filter = ("phase", "status", "priority")
    search_fields = ("code", "name", "customer_name")


@admin.register(Milestone)
class MilestoneAdmin(admin.ModelAdmin):
    list_display = ("title", "program", "status", "due_date", "owner")
    list_filter = ("status",)


@admin.register(ProjectTask)
class ProjectTaskAdmin(admin.ModelAdmin):
    list_display = ("title", "program", "milestone", "status", "priority", "assignee", "due_date")
    list_filter = ("status", "priority")


@admin.register(ProgramRisk)
class ProgramRiskAdmin(admin.ModelAdmin):
    list_display = ("title", "program", "severity", "likelihood", "status", "owner")
    list_filter = ("severity", "likelihood", "status")
