"""Views for Module 4: Supply Chain & Materials Visibility."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import F, Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import AuditLog, User
from apps.accounts.permissions import role_required
from apps.accounts.services import log_audit

from .forms import (
    InventoryRecordForm,
    MaterialForm,
    PurchaseOrderForm,
    PurchaseOrderItemFormSet,
    SupplierForm,
)
from .models import InventoryRecord, Material, PurchaseOrder, Supplier
from .services import check_low_stock_alert, recalculate_po_total, receive_purchase_order

SC_MANAGERS = (User.Role.ADMIN, User.Role.SUPPLY_CHAIN_MANAGER)
PO_CREATORS = (User.Role.ADMIN, User.Role.SUPPLY_CHAIN_MANAGER, User.Role.PRODUCTION_MANAGER)


@login_required
def overview(request):
    low_stock_qs = InventoryRecord.objects.select_related("material", "plant").filter(
        quantity_on_hand__lte=F("material__reorder_level")
    )
    open_pos = PurchaseOrder.objects.exclude(
        status__in=[PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED]
    )
    open_po_value = open_pos.aggregate(total=Sum("total_amount"))["total"] or 0
    late_pos_count = open_pos.filter(expected_delivery_date__lt=timezone.localdate()).count()

    return render(
        request,
        "supply_chain/overview.html",
        {
            "kpis": {
                "active_suppliers": Supplier.objects.filter(status=Supplier.Status.ACTIVE).count(),
                "low_stock_count": low_stock_qs.count(),
                "open_po_value": open_po_value,
                "late_pos_count": late_pos_count,
            },
            "low_stock_items": low_stock_qs[:6],
            "recent_pos": PurchaseOrder.objects.select_related("supplier", "destination_plant")[:6],
            "can_manage": request.user.has_role(*SC_MANAGERS),
            "can_create_po": request.user.has_role(*PO_CREATORS),
        },
    )


@login_required
def supplier_list(request):
    query = request.GET.get("q", "").strip()
    qs = Supplier.objects.all()
    if query:
        qs = qs.filter(Q(code__icontains=query) | Q(name__icontains=query) | Q(country__icontains=query))
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(
        request,
        "supply_chain/supplier_list.html",
        {"page_obj": page_obj, "query": query, "can_manage": request.user.has_role(*SC_MANAGERS)},
    )


@role_required(*SC_MANAGERS)
def supplier_create(request):
    if request.method == "POST":
        form = SupplierForm(request.POST)
        if form.is_valid():
            sup = form.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="supply_chain",
                object_type="Supplier",
                object_id=sup.pk,
                summary=f"Created supplier '{sup.code} — {sup.name}'.",
                request=request,
            )
            messages.success(request, f"Supplier '{sup.name}' added.")
            return redirect("supply_chain:supplier_list")
    else:
        form = SupplierForm()
    return render(
        request,
        "supply_chain/generic_form.html",
        {"form": form, "title": "Add Supplier", "submit_label": "Save Supplier", "back_url": "/supply-chain/suppliers/"},
    )


@role_required(*SC_MANAGERS)
def supplier_update(request, pk):
    sup = get_object_or_404(Supplier, pk=pk)
    if request.method == "POST":
        form = SupplierForm(request.POST, instance=sup)
        if form.is_valid():
            sup = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="supply_chain",
                object_type="Supplier",
                object_id=sup.pk,
                summary=f"Updated supplier '{sup.code}'.",
                request=request,
            )
            messages.success(request, "Supplier updated.")
            return redirect("supply_chain:supplier_list")
    else:
        form = SupplierForm(instance=sup)
    return render(
        request,
        "supply_chain/generic_form.html",
        {"form": form, "title": f"Edit Supplier — {sup.code}", "submit_label": "Save Changes", "back_url": "/supply-chain/suppliers/"},
    )


@role_required(*SC_MANAGERS)
@require_POST
def supplier_delete(request, pk):
    sup = get_object_or_404(Supplier, pk=pk)
    name = sup.name
    try:
        sup.delete()
        log_audit(
            action=AuditLog.Action.DELETE,
            module="supply_chain",
            object_type="Supplier",
            object_id=pk,
            summary=f"Deleted supplier '{name}'.",
            request=request,
        )
        messages.success(request, f"Supplier '{name}' deleted.")
    except ProtectedError:
        messages.error(request, f"Cannot delete supplier '{name}' because purchase orders reference it.")
    return redirect("supply_chain:supplier_list")


@login_required
def material_list(request):
    query = request.GET.get("q", "").strip()
    qs = Material.objects.select_related("preferred_supplier").all()
    if query:
        qs = qs.filter(Q(sku__icontains=query) | Q(name__icontains=query) | Q(category__icontains=query))
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(
        request,
        "supply_chain/material_list.html",
        {"page_obj": page_obj, "query": query, "can_manage": request.user.has_role(*SC_MANAGERS)},
    )


@role_required(*SC_MANAGERS)
def material_create(request):
    if request.method == "POST":
        form = MaterialForm(request.POST)
        if form.is_valid():
            mat = form.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="supply_chain",
                object_type="Material",
                object_id=mat.pk,
                summary=f"Added material '{mat.sku} — {mat.name}'.",
                request=request,
            )
            messages.success(request, f"Material '{mat.sku}' added.")
            return redirect("supply_chain:material_list")
    else:
        form = MaterialForm()
    return render(
        request,
        "supply_chain/generic_form.html",
        {"form": form, "title": "Add Material", "submit_label": "Save Material", "back_url": "/supply-chain/materials/"},
    )


@role_required(*SC_MANAGERS)
def material_update(request, pk):
    mat = get_object_or_404(Material, pk=pk)
    if request.method == "POST":
        form = MaterialForm(request.POST, instance=mat)
        if form.is_valid():
            mat = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="supply_chain",
                object_type="Material",
                object_id=mat.pk,
                summary=f"Updated material '{mat.sku}'.",
                request=request,
            )
            messages.success(request, "Material updated.")
            return redirect("supply_chain:material_list")
    else:
        form = MaterialForm(instance=mat)
    return render(
        request,
        "supply_chain/generic_form.html",
        {"form": form, "title": f"Edit Material — {mat.sku}", "submit_label": "Save Changes", "back_url": "/supply-chain/materials/"},
    )


@role_required(*SC_MANAGERS)
@require_POST
def material_delete(request, pk):
    mat = get_object_or_404(Material, pk=pk)
    sku = mat.sku
    try:
        mat.delete()
        log_audit(
            action=AuditLog.Action.DELETE,
            module="supply_chain",
            object_type="Material",
            object_id=pk,
            summary=f"Deleted material '{sku}'.",
            request=request,
        )
        messages.success(request, f"Material '{sku}' deleted.")
    except ProtectedError:
        messages.error(request, f"Cannot delete material '{sku}' because PO line items reference it.")
    return redirect("supply_chain:material_list")


@login_required
def inventory_list(request):
    show_low = request.GET.get("low", "") == "1"
    qs = InventoryRecord.objects.select_related("material", "plant").all()
    if show_low:
        qs = qs.filter(quantity_on_hand__lte=F("material__reorder_level"))
    page_obj = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(
        request,
        "supply_chain/inventory_list.html",
        {"page_obj": page_obj, "show_low": show_low, "can_manage": request.user.has_role(*SC_MANAGERS)},
    )


@role_required(*SC_MANAGERS)
def inventory_upsert(request, pk=None):
    instance = get_object_or_404(InventoryRecord, pk=pk) if pk else None
    if request.method == "POST":
        form = InventoryRecordForm(request.POST, instance=instance)
        if form.is_valid():
            rec = form.save()
            check_low_stock_alert(rec, exclude_user_id=request.user.pk)
            log_audit(
                action=AuditLog.Action.UPDATE if instance else AuditLog.Action.CREATE,
                module="supply_chain",
                object_type="InventoryRecord",
                object_id=rec.pk,
                summary=f"Set stock for {rec.material.sku} @ {rec.plant.code} to {rec.quantity_on_hand}.",
                request=request,
            )
            messages.success(request, "Inventory record saved.")
            return redirect("supply_chain:inventory_list")
    else:
        form = InventoryRecordForm(instance=instance)
    title = f"Edit Inventory — {instance.material.sku}" if instance else "Add Inventory Record"
    return render(
        request,
        "supply_chain/generic_form.html",
        {"form": form, "title": title, "submit_label": "Save Inventory", "back_url": "/supply-chain/inventory/"},
    )


@login_required
def po_list(request):
    status_filter = request.GET.get("status", "").strip()
    query = request.GET.get("q", "").strip()
    qs = PurchaseOrder.objects.select_related("supplier", "destination_plant").all()
    if status_filter:
        qs = qs.filter(status=status_filter)
    if query:
        qs = qs.filter(Q(po_number__icontains=query) | Q(supplier__name__icontains=query))
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))

    return render(
        request,
        "supply_chain/po_list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "status_filter": status_filter,
            "statuses": PurchaseOrder.Status.choices,
            "can_manage": request.user.has_role(*SC_MANAGERS),
            "can_create_po": request.user.has_role(*PO_CREATORS),
        },
    )


@login_required
def po_detail(request, pk):
    po = get_object_or_404(
        PurchaseOrder.objects.select_related("supplier", "destination_plant", "created_by"),
        pk=pk,
    )
    items = po.items.select_related("material").all()
    return render(
        request,
        "supply_chain/po_detail.html",
        {"po": po, "items": items, "can_manage": request.user.has_role(*SC_MANAGERS)},
    )


@role_required(*PO_CREATORS)
def po_create(request):
    if request.method == "POST":
        form = PurchaseOrderForm(request.POST)
        formset = PurchaseOrderItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            po = form.save(commit=False)
            po.created_by = request.user
            po.save()
            formset.instance = po
            formset.save()
            recalculate_po_total(po)
            log_audit(
                action=AuditLog.Action.CREATE,
                module="supply_chain",
                object_type="PurchaseOrder",
                object_id=po.pk,
                summary=f"Created PO '{po.po_number}' (Total: ${po.total_amount}).",
                request=request,
            )
            messages.success(request, f"Purchase order '{po.po_number}' created.")
            return redirect("supply_chain:po_detail", pk=po.pk)
    else:
        form = PurchaseOrderForm()
        formset = PurchaseOrderItemFormSet()

    return render(
        request,
        "supply_chain/po_form.html",
        {"form": form, "formset": formset, "title": "New Purchase Order", "submit_label": "Create Purchase Order"},
    )


@role_required(*SC_MANAGERS)
def po_update(request, pk):
    po = get_object_or_404(PurchaseOrder, pk=pk)
    if request.method == "POST":
        form = PurchaseOrderForm(request.POST, instance=po)
        formset = PurchaseOrderItemFormSet(request.POST, instance=po)
        if form.is_valid() and formset.is_valid():
            po = form.save()
            formset.save()
            recalculate_po_total(po)
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="supply_chain",
                object_type="PurchaseOrder",
                object_id=po.pk,
                summary=f"Updated PO '{po.po_number}' ({po.get_status_display()}).",
                request=request,
            )
            messages.success(request, "Purchase order updated.")
            return redirect("supply_chain:po_detail", pk=po.pk)
    else:
        form = PurchaseOrderForm(instance=po)
        formset = PurchaseOrderItemFormSet(instance=po)

    return render(
        request,
        "supply_chain/po_form.html",
        {"form": form, "formset": formset, "title": f"Edit Purchase Order — {po.po_number}", "submit_label": "Save Changes"},
    )


@role_required(*SC_MANAGERS)
@require_POST
def po_receive(request, pk):
    po = get_object_or_404(PurchaseOrder.objects.select_related("destination_plant"), pk=pk)
    try:
        receive_purchase_order(po)
        log_audit(
            action=AuditLog.Action.STATUS_CHANGE,
            module="supply_chain",
            object_type="PurchaseOrder",
            object_id=po.pk,
            summary=f"Received PO '{po.po_number}' into {po.destination_plant.code}.",
            request=request,
        )
        messages.success(request, f"PO '{po.po_number}' received and inventory updated atomically.")
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect("supply_chain:po_detail", pk=po.pk)


@role_required(*SC_MANAGERS)
@require_POST
def po_delete(request, pk):
    po = get_object_or_404(PurchaseOrder, pk=pk)
    num = po.po_number
    po.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="supply_chain",
        object_type="PurchaseOrder",
        object_id=pk,
        summary=f"Deleted PO '{num}'.",
        request=request,
    )
    messages.success(request, f"Purchase order '{num}' deleted.")
    return redirect("supply_chain:po_list")
