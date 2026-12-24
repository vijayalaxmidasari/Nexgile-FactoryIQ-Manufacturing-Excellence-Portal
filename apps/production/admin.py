from django.contrib import admin

from .models import DowntimeEvent, Plant, ProductionLine, ShiftLog, WorkOrder


@admin.register(Plant)
class PlantAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "location", "manager", "is_active")


@admin.register(ProductionLine)
class ProductionLineAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "plant", "status", "target_units_per_hour", "is_active")
    list_filter = ("plant", "status")


@admin.register(WorkOrder)
class WorkOrderAdmin(admin.ModelAdmin):
    list_display = ("wo_number", "product_name", "line", "planned_qty", "completed_qty", "status", "priority")
    list_filter = ("status", "priority", "line")
    search_fields = ("wo_number", "product_code", "product_name")


@admin.register(ShiftLog)
class ShiftLogAdmin(admin.ModelAdmin):
    list_display = ("work_order", "log_date", "shift", "good_units", "defect_units", "actual_run_minutes")
    list_filter = ("shift", "log_date")


@admin.register(DowntimeEvent)
class DowntimeEventAdmin(admin.ModelAdmin):
    list_display = ("line", "work_order", "reason_category", "started_at", "duration_minutes")
    list_filter = ("reason_category", "line")
