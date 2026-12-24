from django.urls import path

from . import views

app_name = "quality"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("inspections/", views.inspection_list, name="inspection_list"),
    path("inspections/add/", views.inspection_create, name="inspection_create"),
    path("inspections/<int:pk>/edit/", views.inspection_update, name="inspection_update"),
    path("inspections/<int:pk>/delete/", views.inspection_delete, name="inspection_delete"),
    path("ncr/", views.ncr_list, name="ncr_list"),
    path("ncr/add/", views.ncr_create, name="ncr_create"),
    path("ncr/<int:pk>/", views.ncr_detail, name="ncr_detail"),
    path("ncr/<int:pk>/edit/", views.ncr_update, name="ncr_update"),
    path("ncr/<int:pk>/delete/", views.ncr_delete, name="ncr_delete"),
    path("ncr/<int:ncr_pk>/capa/add/", views.capa_create, name="capa_create"),
    path("capa/<int:pk>/edit/", views.capa_update, name="capa_update"),
    path("capa/<int:pk>/delete/", views.capa_delete, name="capa_delete"),
    path("compliance/", views.compliance_list, name="compliance_list"),
    path("compliance/add/", views.compliance_create, name="compliance_create"),
    path("compliance/<int:pk>/edit/", views.compliance_update, name="compliance_update"),
    path("compliance/<int:pk>/delete/", views.compliance_delete, name="compliance_delete"),
]
