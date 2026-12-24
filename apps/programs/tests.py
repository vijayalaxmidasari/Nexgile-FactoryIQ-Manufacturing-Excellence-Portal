"""Automated tests for Module 1: Program / Project Tracking."""
from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Notification, User

from .models import Milestone, Program, ProgramRisk, ProjectTask
from .services import recalculate_program_progress


class ProgramsModuleTests(TestCase):
    def setUp(self):
        self.pm = User.objects.create_user(
            username="pm1",
            email="pm1@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.PROJECT_MANAGER,
        )
        self.employee = User.objects.create_user(
            username="emp1",
            email="emp1@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.EMPLOYEE,
        )
        self.program = Program.objects.create(
            code="PRG-100",
            name="EV Inverter Launch",
            customer_name="Acme Motors",
            manager=self.pm,
            start_date=date.today(),
            target_end_date=date.today() + timedelta(days=90),
            budget=Decimal("100000.00"),
            actual_cost=Decimal("25000.00"),
            created_by=self.pm,
        )

    def test_employee_can_view_but_cannot_mutate_programs(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("programs:program_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("programs:program_detail", args=[self.program.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("programs:program_create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("programs:program_update", args=[self.program.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("programs:program_delete", args=[self.program.pk])).status_code, 403)

    def test_pm_can_create_task_and_triggers_notification_and_progress(self):
        self.client.force_login(self.pm)
        Milestone.objects.create(
            program=self.program,
            title="Design Freeze",
            due_date=date.today() + timedelta(days=10),
            status=Milestone.Status.COMPLETED,
        )
        res = self.client.post(
            reverse("programs:task_create", args=[self.program.pk]),
            {
                "title": "Validate PCB",
                "assignee": self.employee.pk,
                "status": ProjectTask.Status.DONE,
                "priority": ProjectTask.Priority.HIGH,
                "estimated_hours": "12.50",
            },
        )
        self.assertRedirects(res, f"/programs/{self.program.pk}/?tab=tasks")
        self.program.refresh_from_db()
        self.assertEqual(self.program.progress_pct, 100)
        self.assertTrue(Notification.objects.filter(recipient=self.employee, title__icontains="Validate PCB").exists())

    def test_recalculate_progress_weighting(self):
        Milestone.objects.create(
            program=self.program, title="M1", due_date=date.today(), status=Milestone.Status.COMPLETED
        )
        Milestone.objects.create(
            program=self.program, title="M2", due_date=date.today(), status=Milestone.Status.PENDING
        )
        ProjectTask.objects.create(program=self.program, title="T1", status=ProjectTask.Status.DONE)
        ProjectTask.objects.create(program=self.program, title="T2", status=ProjectTask.Status.TODO)
        # 50% of 60 + 50% of 40 = 50%
        self.assertEqual(recalculate_program_progress(self.program), 50)

    def test_high_risk_notifies_owner(self):
        self.client.force_login(self.pm)
        res = self.client.post(
            reverse("programs:risk_create", args=[self.program.pk]),
            {
                "title": "Chip Shortage",
                "severity": ProgramRisk.Severity.HIGH,
                "likelihood": ProgramRisk.Likelihood.HIGH,
                "status": ProgramRisk.Status.OPEN,
                "owner": self.employee.pk,
                "identified_date": date.today().isoformat(),
                "description": "Long lead time on MCU.",
                "mitigation_plan": "Qualify second supplier.",
            },
        )
        self.assertRedirects(res, f"/programs/{self.program.pk}/?tab=risks")
        self.assertTrue(Notification.objects.filter(recipient=self.employee, title__icontains="Chip Shortage").exists())
