from django.shortcuts import render, redirect
from .models import ServiceTicket
from .forms import ServiceTicketForm


def ticket_list(request):
    tickets = ServiceTicket.objects.all().order_by("-created_at")
    return render(
        request,
        "after_sales/ticket_list.html",
        {"tickets": tickets}
    )


def create_ticket(request):
    if request.method == "POST":
        form = ServiceTicketForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("after_sales:ticket_list")
    else:
        form = ServiceTicketForm()

    return render(
        request,
        "after_sales/ticket_form.html",
        {"form": form}
    )