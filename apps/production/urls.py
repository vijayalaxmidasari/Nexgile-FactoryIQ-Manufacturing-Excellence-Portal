from django.urls import path

from . import views

app_name = "production"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("plants/add/", views.plant_create, name="plant_create"),
    path("plants/<int:pk>/edit/", views.plant_update, name="plant_update"),
    path("lines/add/", views.line_create, name="line_create"),
    path("lines/<int:pk>/edit/", views.line_update, name="line_update"),
    path("lines/<int:pk>/delete/", views.line_delete, name="line_delete"),
    path("work-orders/", views.work_order_list, name="work_order_list"),
    path("work-orders/add/", views.work_order_create, name="work_order_create"),
    path("work-orders/<int:pk>/", views.work_order_detail, name="work_order_detail"),
    path("work-orders/<int:pk>/edit/", views.work_order_update, name="work_order_update"),
    path("work-orders/<int:pk>/delete/", views.work_order_delete, name="work_order_delete"),
    path("work-orders/<int:wo_pk>/shifts/add/", views.shift_log_create, name="shift_log_create"),
    path("shifts/<int:pk>/delete/", views.shift_log_delete, name="shift_log_delete"),
    path("downtime/", views.downtime_list, name="downtime_list"),
    path("downtime/add/", views.downtime_create, name="downtime_create"),
    path("downtime/<int:pk>/delete/", views.downtime_delete, name="downtime_delete"),
]
