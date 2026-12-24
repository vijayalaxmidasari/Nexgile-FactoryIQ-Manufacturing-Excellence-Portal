from django.contrib import admin

from .models import InventoryRecord, Material, PurchaseOrder, PurchaseOrderItem, Supplier


class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 1


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "country", "rating", "on_time_delivery_pct", "status")
    list_filter = ("status",)


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "category", "unit_of_measure", "unit_cost", "reorder_level")


@admin.register(InventoryRecord)
class InventoryRecordAdmin(admin.ModelAdmin):
    list_display = ("material", "plant", "quantity_on_hand", "reserved_qty", "warehouse_bin", "last_updated")
    list_filter = ("plant",)


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("po_number", "supplier", "destination_plant", "status", "total_amount", "expected_delivery_date")
    list_filter = ("status",)
    inlines = [PurchaseOrderItemInline]
