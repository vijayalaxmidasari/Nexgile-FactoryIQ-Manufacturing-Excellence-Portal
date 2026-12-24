from django.urls import path

from . import views

app_name = "programs"

urlpatterns = [
    path("", views.program_list, name="program_list"),
    path("add/", views.program_create, name="program_create"),
    path("<int:pk>/", views.program_detail, name="program_detail"),
    path("<int:pk>/edit/", views.program_update, name="program_update"),
    path("<int:pk>/delete/", views.program_delete, name="program_delete"),
    path("<int:program_pk>/milestones/add/", views.milestone_create, name="milestone_create"),
    path("milestones/<int:pk>/edit/", views.milestone_update, name="milestone_update"),
    path("milestones/<int:pk>/delete/", views.milestone_delete, name="milestone_delete"),
    path("<int:program_pk>/tasks/add/", views.task_create, name="task_create"),
    path("tasks/<int:pk>/edit/", views.task_update, name="task_update"),
    path("tasks/<int:pk>/delete/", views.task_delete, name="task_delete"),
    path("<int:program_pk>/risks/add/", views.risk_create, name="risk_create"),
    path("risks/<int:pk>/edit/", views.risk_update, name="risk_update"),
    path("risks/<int:pk>/delete/", views.risk_delete, name="risk_delete"),
]
