from django.test import TestCase
from .models import ServiceTicket


class ServiceTicketModelTest(TestCase):
    def test_create_service_ticket(self):
        ticket = ServiceTicket.objects.create(
            ticket_number="TKT-001",
            customer_name="Test Customer",
            product_name="Test Product",
            issue_description="Testing service ticket",
        )
        self.assertEqual(ticket.status, "Open")
        self.assertEqual(str(ticket), "TKT-001")