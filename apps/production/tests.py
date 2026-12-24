"""Automated tests for Module 2: Production Visibility and OEE calculation."""
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User

from .models import DowntimeEvent, Plant, ProductionLine, ShiftLog, WorkOrder
from .services import calculate_oee


class ProductionModuleTests(TestCase):
    def setUp(self):
        self.prod_mgr = User.objects.create_user(
            username="prod_mgr",
            email="prod@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.PRODUCTION_MANAGER,
        )
        self.employee = User.objects.create_user(
            username="emp_prod",
            email="emp_prod@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.EMPLOYEE,
        )
        self.plant = Plant.objects.create(code="PLT-1", name="Main Plant", location="Chennai")
        self.line = ProductionLine.objects.create(
            plant=self.plant,
            code="L-01",
            name="Assembly Line 1",
            status=ProductionLine.Status.RUNNING,
            target_units_per_hour=120,
        )
        now = timezone.now()
        self.wo = WorkOrder.objects.create(
            wo_number="WO-1001",
            line=self.line,
            product_code="SKU-A1",
            product_name="Sensor Housing",
            planned_qty=1000,
            completed_qty=500,
            scrap_qty=10,
            planned_start=now,
            planned_end=now + timedelta(hours=8),
            status=WorkOrder.Status.IN_PROGRESS,
        )

    def test_employee_can_view_but_cannot_mutate_production(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("production:overview")).status_code, 200)
        self.assertEqual(self.client.get(reverse("production:work_order_detail", args=[self.wo.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("production:work_order_create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("production:line_create")).status_code, 403)

    def test_oee_calculation(self):
        # Planned: 480m, Run: 432m -> Availability = 90.0%
        # Ideal cycle: 30s, Total units: 720 (684 good + 36 defect) -> Ideal output = 21600s, Run = 25920s -> Perf = 83.3%
        # Quality = 684 / 720 = 95.0%
        # OEE = 0.90 * 0.83333 * 0.95 = 0.7125 -> 71.2% / 71.3%
        ShiftLog.objects.create(
            work_order=self.wo,
            planned_minutes=480,
            actual_run_minutes=432,
            ideal_cycle_time_sec=Decimal("30.00"),
            good_units=684,
            defect_units=36,
        )
        metrics = calculate_oee(self.wo.shift_logs.all())
        self.assertEqual(metrics["availability"], 90.0)
        self.assertEqual(metrics["performance"], 83.3)
        self.assertEqual(metrics["quality"], 95.0)
        self.assertEqual(metrics["oee"], 71.2)

    def test_downtime_auto_computes_duration(self):
        start = timezone.now()
        end = start + timedelta(minutes=45)
        dt = DowntimeEvent.objects.create(
            line=self.line,
            work_order=self.wo,
            reason_category=DowntimeEvent.ReasonCategory.BREAKDOWN,
            started_at=start,
            ended_at=end,
            reported_by=self.prod_mgr,
        )
        self.assertEqual(dt.duration_minutes, 45)

    def test_protected_line_cannot_be_deleted_when_referenced(self):
        self.client.force_login(self.prod_mgr)
        res = self.client.post(reverse("production:line_delete", args=[self.line.pk]), follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(ProductionLine.objects.filter(pk=self.line.pk).exists())
        self.assertContains(res, "Cannot delete line")
