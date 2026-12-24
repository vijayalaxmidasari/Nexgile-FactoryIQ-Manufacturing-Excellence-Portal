"""
Models for Module 4: Supply Chain & Materials Visibility.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.production.models import Plant


class Supplier(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        PROBATION = "PROBATION", "Probation"
        INACTIVE = "INACTIVE", "Inactive"

    code = models.CharField(max_length=24, unique=True)
    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    country = models.CharField(max_length=80, blank=True)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("4.00"))
    on_time_delivery_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("95.00"))
    lead_time_days = models.PositiveIntegerField(default=7)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "suppliers"
        ordering = ["name"]

    @property
    def status_badge_class(self):
        return {
            self.Status.ACTIVE: "text-bg-success",
            self.Status.PROBATION: "text-bg-warning",
            self.Status.INACTIVE: "text-bg-secondary",
        }.get(self.status, "text-bg-secondary")

    def __str__(self):
        return f"{self.code} — {self.name}"


class Material(models.Model):
    sku = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=80, blank=True)
    unit_of_measure = models.CharField(max_length=16, default="PCS")
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    reorder_level = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    preferred_supplier = models.ForeignKey(
        Supplier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="materials",
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "materials"
        ordering = ["sku"]

    def __str__(self):
        return f"{self.sku} — {self.name}"


class InventoryRecord(models.Model):
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name="inventory_records")
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="inventory_records")
    quantity_on_hand = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    reserved_qty = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    warehouse_bin = models.CharField(max_length=40, blank=True)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "inventory_records"
        ordering = ["plant__code", "material__sku"]
        constraints = [
            models.UniqueConstraint(fields=["material", "plant"], name="unique_material_plant_inventory"),
        ]

    @property
    def available_qty(self):
        return self.quantity_on_hand - self.reserved_qty

    @property
    def is_low_stock(self):
        return self.quantity_on_hand <= self.material.reorder_level

    def __str__(self):
        return f"{self.material.sku} @ {self.plant.code}: {self.quantity_on_hand}"


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        APPROVED = "APPROVED", "Approved"
        SHIPPED = "SHIPPED", "Shipped"
        RECEIVED = "RECEIVED", "Received"
        CANCELLED = "CANCELLED", "Cancelled"

    po_number = models.CharField(max_length=32, unique=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    destination_plant = models.ForeignKey(
        Plant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incoming_purchase_orders",
    )
    order_date = models.DateField(default=timezone.localdate)
    expected_delivery_date = models.DateField(db_index=True)
    actual_delivery_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT, db_index=True)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_purchase_orders",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "purchase_orders"
        ordering = ["-created_at", "-id"]

    @property
    def status_badge_class(self):
        return {
            self.Status.DRAFT: "text-bg-secondary",
            self.Status.SUBMITTED: "text-bg-info",
            self.Status.APPROVED: "text-bg-primary",
            self.Status.SHIPPED: "text-bg-warning",
            self.Status.RECEIVED: "text-bg-success",
            self.Status.CANCELLED: "text-bg-danger",
        }.get(self.status, "text-bg-secondary")

    @property
    def is_late(self):
        return (
            self.status not in (self.Status.RECEIVED, self.Status.CANCELLED)
            and self.expected_delivery_date < timezone.localdate()
        )

    def __str__(self):
        return f"{self.po_number} — {self.supplier.name}"


class PurchaseOrderItem(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="po_items")
    quantity_ordered = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_received = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "purchase_order_items"

    @property
    def line_total(self):
        return self.quantity_ordered * self.unit_price

    def __str__(self):
        return f"{self.purchase_order.po_number} · {self.material.sku}"
