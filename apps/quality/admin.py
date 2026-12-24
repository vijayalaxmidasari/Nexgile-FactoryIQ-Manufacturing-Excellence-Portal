from django.contrib import admin

from .models import CAPAAction, ComplianceRecord, NonConformance, QualityInspection


@admin.register(QualityInspection)
class QualityInspectionAdmin(admin.ModelAdmin):
    list_display = ("inspection_code", "work_order", "inspection_type", "result", "passed_qty", "failed_qty", "inspected_at")
    list_filter = ("inspection_type", "result")


@admin.register(NonConformance)
class NonConformanceAdmin(admin.ModelAdmin):
    list_display = ("ncr_number", "title", "severity", "status", "work_order", "assigned_to", "created_at")
    list_filter = ("severity", "status")


@admin.register(CAPAAction)
class CAPAActionAdmin(admin.ModelAdmin):
    list_display = ("capa_number", "ncr", "action_type", "owner", "due_date", "status")
    list_filter = ("action_type", "status")


@admin.register(ComplianceRecord)
class ComplianceRecordAdmin(admin.ModelAdmin):
    list_display = ("standard_name", "certificate_number", "status", "audit_date", "expiry_date")
    list_filter = ("status",)
