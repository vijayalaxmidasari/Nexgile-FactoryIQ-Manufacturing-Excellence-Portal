from django.urls import path

from . import views

app_name = "supply_chain"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("suppliers/", views.supplier_list, name="supplier_list"),
    path("suppliers/add/", views.supplier_create, name="supplier_create"),
    path("suppliers/<int:pk>/edit/", views.supplier_update, name="supplier_update"),
    path("suppliers/<int:pk>/delete/", views.supplier_delete, name="supplier_delete"),
    path("materials/", views.material_list, name="material_list"),
    path("materials/add/", views.material_create, name="material_create"),
    path("materials/<int:pk>/edit/", views.material_update, name="material_update"),
    path("materials/<int:pk>/delete/", views.material_delete, name="material_delete"),
    path("inventory/", views.inventory_list, name="inventory_list"),
    path("inventory/add/", views.inventory_upsert, name="inventory_create"),
    path("inventory/<int:pk>/edit/", views.inventory_upsert, name="inventory_update"),
    path("purchase-orders/", views.po_list, name="po_list"),
    path("purchase-orders/add/", views.po_create, name="po_create"),
    path("purchase-orders/<int:pk>/", views.po_detail, name="po_detail"),
    path("purchase-orders/<int:pk>/edit/", views.po_update, name="po_update"),
    path("purchase-orders/<int:pk>/receive/", views.po_receive, name="po_receive"),
    path("purchase-orders/<int:pk>/delete/", views.po_delete, name="po_delete"),
]
