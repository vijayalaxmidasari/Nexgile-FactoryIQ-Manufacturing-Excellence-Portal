"""Supply Chain services: PO totals, atomic PO receiving, and low-stock checks."""
from decimal import Decimal

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.accounts.models import Notification, User
from apps.accounts.services import notify_roles

from .models import InventoryRecord, PurchaseOrder


def recalculate_po_total(po: PurchaseOrder) -> Decimal:
    total = sum((item.line_total for item in po.items.all()), Decimal("0.00"))
    po.total_amount = total
    po.save(update_fields=["total_amount"])
    return total


def check_low_stock_alert(record: InventoryRecord, exclude_user_id=None):
    """Alert Supply Chain Managers & Admins when inventory hits or falls below reorder level."""
    if record.is_low_stock:
        notify_roles(
            (User.Role.ADMIN, User.Role.SUPPLY_CHAIN_MANAGER),
            title=f"Low Stock Alert: {record.material.sku}",
            message=(
                f"{record.material.name} at {record.plant.name} is at "
                f"{record.quantity_on_hand} {record.material.unit_of_measure} "
                f"(Reorder level: {record.material.reorder_level})."
            ),
            category=Notification.Category.SUPPLY_CHAIN,
            severity=Notification.Severity.WARNING,
            link_url="/supply-chain/inventory/",
            exclude_user_id=exclude_user_id,
        )


def receive_purchase_order(po: PurchaseOrder):
    """
    Atomically mark a PurchaseOrder as RECEIVED and increment destination plant inventory
    by the remaining unreceived quantity for each line item.
    """
    if po.status == PurchaseOrder.Status.RECEIVED:
        raise ValueError("This purchase order has already been received.")
    if po.status == PurchaseOrder.Status.CANCELLED:
        raise ValueError("Cancelled purchase orders cannot be received.")
    if po.destination_plant is None:
        raise ValueError("Assign a destination plant to the purchase order before receiving.")

    with transaction.atomic():
        for item in po.items.select_related("material").all():
            remaining = item.quantity_ordered - item.quantity_received
            if remaining <= 0:
                continue
            record, _ = InventoryRecord.objects.select_for_update().get_or_create(
                material=item.material,
                plant=po.destination_plant,
                defaults={"quantity_on_hand": Decimal("0.00"), "reserved_qty": Decimal("0.00")},
            )
            record.quantity_on_hand = F("quantity_on_hand") + remaining
            record.save(update_fields=["quantity_on_hand", "last_updated"])
            item.quantity_received = item.quantity_ordered
            item.save(update_fields=["quantity_received"])

        po.status = PurchaseOrder.Status.RECEIVED
        po.actual_delivery_date = timezone.localdate()
        po.save(update_fields=["status", "actual_delivery_date"])

    return po
