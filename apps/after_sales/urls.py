from django.urls import path
from . import views

app_name = "after_sales"

urlpatterns = [
    path("", views.ticket_list, name="ticket_list"),
    path("new/", views.create_ticket, name="create_ticket"),
]