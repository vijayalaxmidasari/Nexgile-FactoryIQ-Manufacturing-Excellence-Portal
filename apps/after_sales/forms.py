from django import forms
from .models import ServiceTicket


class ServiceTicketForm(forms.ModelForm):
    class Meta:
        model = ServiceTicket
        fields = [
            "ticket_number",
            "customer_name",
            "product_name",
            "issue_description",
            "status",
        ]
        widgets = {
            "issue_description": forms.Textarea(attrs={"rows": 4}),
        }