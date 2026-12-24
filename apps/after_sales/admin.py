from django.contrib import admin
from .models import ServiceTicket


@admin.register(ServiceTicket)
class ServiceTicketAdmin(admin.ModelAdmin):
    list_display = (
        "ticket_number",
        "customer_name",
        "product_name",
        "status",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("ticket_number", "customer_name", "product_name")