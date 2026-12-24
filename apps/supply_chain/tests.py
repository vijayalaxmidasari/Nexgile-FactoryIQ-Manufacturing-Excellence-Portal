"""Automated tests for Module 4: Supply Chain & Materials Visibility."""
from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Notification, User
from apps.production.models import Plant

from .models import InventoryRecord, Material, PurchaseOrder, PurchaseOrderItem, Supplier
from .services import check_low_stock_alert, recalculate_po_total, receive_purchase_order


class SupplyChainModuleTests(TestCase):
    def setUp(self):
        self.scm = User.objects.create_user(
            username="scm1",
            email="scm1@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.SUPPLY_CHAIN_MANAGER,
        )
        self.employee = User.objects.create_user(
            username="emp_sc",
            email="emp_sc@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.EMPLOYEE,
        )
        self.plant = Plant.objects.create(code="PS1", name="Plant SC")
        self.supplier = Supplier.objects.create(code="SUP-1", name="Precision Metals Ltd")
        self.material = Material.objects.create(
            sku="MAT-100",
            name="Aluminum Rod",
            unit_of_measure="KG",
            unit_cost=Decimal("12.50"),
            reorder_level=Decimal("50.00"),
            preferred_supplier=self.supplier,
        )

    def test_employee_can_view_but_cannot_mutate_supply_chain(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("supply_chain:overview")).status_code, 200)
        self.assertEqual(self.client.get(reverse("supply_chain:supplier_create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("supply_chain:po_create")).status_code, 403)

    def test_po_total_and_atomic_receive_updates_inventory(self):
        po = PurchaseOrder.objects.create(
            po_number="PO-2026-01",
            supplier=self.supplier,
            destination_plant=self.plant,
            expected_delivery_date=date.today() + timedelta(days=5),
            status=PurchaseOrder.Status.APPROVED,
            created_by=self.scm,
        )
        PurchaseOrderItem.objects.create(
            purchase_order=po,
            material=self.material,
            quantity_ordered=Decimal("120.00"),
            unit_price=Decimal("12.50"),
        )
        self.assertEqual(recalculate_po_total(po), Decimal("1500.00"))

        receive_purchase_order(po)
        po.refresh_from_db()
        self.assertEqual(po.status, PurchaseOrder.Status.RECEIVED)
        inv = InventoryRecord.objects.get(material=self.material, plant=self.plant)
        self.assertEqual(inv.quantity_on_hand, Decimal("120.00"))

        # Receiving again must raise ValueError
        with self.assertRaises(ValueError):
            receive_purchase_order(po)

    def test_low_stock_alert_notifies_scm(self):
        rec = InventoryRecord.objects.create(
            material=self.material,
            plant=self.plant,
            quantity_on_hand=Decimal("20.00"),
        )
        check_low_stock_alert(rec)
        self.assertTrue(Notification.objects.filter(recipient=self.scm, title__icontains="MAT-100").exists())
