from .models import ServiceTicket


def get_service_tickets():
    return ServiceTicket.objects.all().order_by("-created_at")


def get_open_tickets():
    return ServiceTicket.objects.filter(status="Open").order_by("-created_at")


def create_service_ticket(data):
    return ServiceTicket.objects.create(**data)