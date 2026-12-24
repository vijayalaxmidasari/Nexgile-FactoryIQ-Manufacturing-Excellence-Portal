"""Automated tests for authentication, 7-role RBAC, notifications, and audit logs."""
from django.test import TestCase
from django.urls import reverse

from .models import AuditLog, Notification, User
from .services import create_notification, log_audit, notify_roles


class AccountsAndRBACTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_user",
            email="admin@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.ADMIN,
        )
        self.employee = User.objects.create_user(
            username="emp_user",
            email="emp@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.EMPLOYEE,
        )

    def test_home_redirects_anonymous_user_to_login(self):
        response = self.client.get(reverse("home"))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next=/")

    def test_login_and_logout_create_audit_logs(self):
        res = self.client.post(
            reverse("accounts:login"),
            {"username": "admin_user", "password": "StrongPassword!123"},
        )
        self.assertRedirects(res, reverse("home"))
        self.assertTrue(AuditLog.objects.filter(actor=self.admin, action=AuditLog.Action.LOGIN).exists())

        res_out = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(res_out, reverse("accounts:login"))
        self.assertTrue(AuditLog.objects.filter(actor=self.admin, action=AuditLog.Action.LOGOUT).exists())

    def test_rbac_blocks_employee_from_admin_pages(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("accounts:user_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:audit_log_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:user_create")).status_code, 403)

    def test_admin_can_access_user_management_and_audit_logs(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("accounts:user_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:audit_log_list")).status_code, 200)

    def test_admin_can_create_user_with_role_and_welcome_notification(self):
        self.client.force_login(self.admin)
        res = self.client.post(
            reverse("accounts:user_create"),
            {
                "username": "quality_lead",
                "email": "quality@factoryiq.local",
                "first_name": "Priya",
                "last_name": "Nair",
                "role": User.Role.QUALITY_MANAGER,
                "department": "Quality",
                "job_title": "Quality Manager",
                "phone": "555-0100",
                "is_active": "on",
                "password1": "ComplexPass!987",
                "password2": "ComplexPass!987",
            },
        )
        self.assertRedirects(res, reverse("accounts:user_list"))
        created = User.objects.get(username="quality_lead")
        self.assertEqual(created.role, User.Role.QUALITY_MANAGER)
        self.assertTrue(Notification.objects.filter(recipient=created).exists())
        self.assertTrue(AuditLog.objects.filter(action=AuditLog.Action.CREATE, object_id=str(created.pk)).exists())

    def test_profile_update_cannot_escalate_role(self):
        self.client.force_login(self.employee)
        res = self.client.post(
            reverse("accounts:profile"),
            {
                "form_type": "profile",
                "profile-first_name": "Alex",
                "profile-last_name": "Rivera",
                "profile-email": "emp@factoryiq.local",
                "profile-department": "Assembly",
                "profile-job_title": "Operator",
                "profile-phone": "555-0199",
                "profile-role": User.Role.ADMIN,
            },
        )
        self.assertRedirects(res, reverse("accounts:profile"))
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.first_name, "Alex")
        self.assertEqual(self.employee.role, User.Role.EMPLOYEE)

    def test_notification_summary_and_mark_read(self):
        n = create_notification(
            recipient=self.employee,
            title="Test Alert",
            message="Please review item.",
            severity=Notification.Severity.WARNING,
        )
        self.client.force_login(self.employee)
        summary = self.client.get(reverse("accounts:notification_summary_api")).json()
        self.assertEqual(summary["unread_count"], 1)
        self.assertEqual(summary["items"][0]["title"], "Test Alert")

        res = self.client.post(
            reverse("accounts:notification_mark_read", args=[n.pk]),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(res.json()["unread_count"], 0)
        n.refresh_from_db()
        self.assertTrue(n.is_read)

    def test_notify_roles_targets_matching_role(self):
        pm = User.objects.create_user(
            username="pm_user",
            email="pm@factoryiq.local",
            password="StrongPassword!123",
            role=User.Role.PROJECT_MANAGER,
        )
        sent = notify_roles(
            [User.Role.PROJECT_MANAGER],
            title="Milestone Due",
            message="Milestone M1 is due soon.",
            category=Notification.Category.PROGRAM,
        )
        self.assertEqual(sent, 1)
        self.assertTrue(Notification.objects.filter(recipient=pm, title="Milestone Due").exists())
        self.assertFalse(Notification.objects.filter(recipient=self.employee, title="Milestone Due").exists())

    def test_superuser_defaults_to_admin_role(self):
        su = User.objects.create_superuser(
            username="cli_root",
            email="cli_root@factoryiq.local",
            password="StrongPassword!123",
        )
        self.assertEqual(su.role, User.Role.ADMIN)
        self.assertTrue(su.is_portal_admin)

    def test_log_audit_helper(self):
        entry = log_audit(
            actor=self.admin,
            action=AuditLog.Action.EXPORT,
            module="reports",
            summary="Exported sample CSV",
        )
        self.assertEqual(entry.module, "reports")
