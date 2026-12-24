from django.db import models


class ServiceTicket(models.Model):
    STATUS_CHOICES = [
        ("Open", "Open"),
        ("In Progress", "In Progress"),
        ("Resolved", "Resolved"),
        ("Closed", "Closed"),
    ]

    ticket_number = models.CharField(max_length=50, unique=True)
    customer_name = models.CharField(max_length=150)
    product_name = models.CharField(max_length=150)
    issue_description = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Open"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.ticket_number