"""Automated tests for Module 3: Quality Management & Compliance."""
from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Notification, User
from apps.production.models import Plant, ProductionLine, WorkOrder

from .models import CAPAAction, ComplianceRecord, NonConformance, QualityInspection
from .services import calculate_fpy, expiring_compliance_count


class QualityModuleTests(TestCase):
    def setUp(self):
        self.qm = User.objects.create_user(
            username="qm1",
            email="qm1@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.QUALITY_MANAGER,
        )
        self.prod_mgr = User.objects.create_user(
            username="pm_q",
            email="pm_q@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.PRODUCTION_MANAGER,
        )
        self.employee = User.objects.create_user(
            username="emp_q",
            email="emp_q@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.EMPLOYEE,
        )
        plant = Plant.objects.create(code="PQ1", name="Plant Q")
        line = ProductionLine.objects.create(plant=plant, code="LQ1", name="Line Q")
        now = timezone.now()
        self.wo = WorkOrder.objects.create(
            wo_number="WO-Q1",
            line=line,
            product_code="SKU-Q",
            product_name="Valve",
            planned_qty=100,
            planned_start=now,
            planned_end=now + timedelta(hours=4),
        )

    def test_fpy_calculation(self):
        QualityInspection.objects.create(
            inspection_code="INS-1",
            work_order=self.wo,
            sample_size=100,
            passed_qty=92,
            failed_qty=8,
            result=QualityInspection.Result.CONDITIONAL,
        )
        self.assertEqual(calculate_fpy(), 92.0)

    def test_production_manager_can_log_critical_ncr_and_notifies_qm(self):
        self.client.force_login(self.prod_mgr)
        res = self.client.post(
            reverse("quality:ncr_create"),
            {
                "ncr_number": "NCR-900",
                "work_order": self.wo.pk,
                "title": "Crack in housing",
                "severity": NonConformance.Severity.CRITICAL,
                "status": NonConformance.Status.OPEN,
                "description": "Hairline fracture detected.",
            },
        )
        ncr = NonConformance.objects.get(ncr_number="NCR-900")
        self.assertRedirects(res, reverse("quality:ncr_detail", args=[ncr.pk]))
        self.assertTrue(Notification.objects.filter(recipient=self.qm, title__icontains="NCR-900").exists())

    def test_employee_cannot_create_inspection_or_capa(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("quality:overview")).status_code, 200)
        self.assertEqual(self.client.get(reverse("quality:inspection_create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("quality:ncr_create")).status_code, 403)

    def test_expiring_compliance_and_capa_notification(self):
        ComplianceRecord.objects.create(
            standard_name="ISO 9001:2015",
            audit_date=date.today() - timedelta(days=350),
            expiry_date=date.today() + timedelta(days=15),
            status=ComplianceRecord.Status.COMPLIANT,
        )
        self.assertEqual(expiring_compliance_count(30), 1)
        ncr = NonConformance.objects.create(ncr_number="NCR-901", title="Label issue")
        self.client.force_login(self.qm)
        self.client.post(
            reverse("quality:capa_create", args=[ncr.pk]),
            {
                "capa_number": "CAPA-01",
                "action_type": CAPAAction.ActionType.CORRECTIVE,
                "owner": self.employee.pk,
                "due_date": (date.today() + timedelta(days=7)).isoformat(),
                "status": CAPAAction.Status.OPEN,
                "description": "Update print template.",
            },
        )
        self.assertTrue(Notification.objects.filter(recipient=self.employee, title__icontains="CAPA-01").exists())
