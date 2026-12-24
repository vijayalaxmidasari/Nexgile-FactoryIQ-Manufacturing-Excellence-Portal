"""Views for Module 2: Production Visibility."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import AuditLog, User
from apps.accounts.permissions import role_required
from apps.accounts.services import log_audit

from .forms import DowntimeEventForm, PlantForm, ProductionLineForm, ShiftLogForm, WorkOrderForm
from .models import DowntimeEvent, Plant, ProductionLine, ShiftLog, WorkOrder
from .services import calculate_oee

PRODUCTION_EDITORS = (User.Role.ADMIN, User.Role.PRODUCTION_MANAGER)


@login_required
def overview(request):
    """Live production floor overview: KPIs, OEE summary, line status cards, recent work orders."""
    lines = ProductionLine.objects.select_related("plant").all()
    plants = Plant.objects.all()
    oee = calculate_oee(ShiftLog.objects.all())
    total_downtime_min = DowntimeEvent.objects.aggregate(total=Sum("duration_minutes"))["total"] or 0
    recent_work_orders = WorkOrder.objects.select_related("line", "program", "supervisor").all()[:8]

    return render(
        request,
        "production/overview.html",
        {
            "lines": lines,
            "plants": plants,
            "oee": oee,
            "active_wo_count": WorkOrder.objects.filter(status=WorkOrder.Status.IN_PROGRESS).count(),
            "running_lines_count": lines.filter(status=ProductionLine.Status.RUNNING).count(),
            "total_lines_count": lines.count(),
            "total_downtime_hours": round(total_downtime_min / 60, 1),
            "recent_work_orders": recent_work_orders,
            "can_edit": request.user.has_role(*PRODUCTION_EDITORS),
        },
    )


@login_required
def work_order_list(request):
    query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    qs = WorkOrder.objects.select_related("line", "line__plant", "program", "supervisor").all()
    if query:
        qs = qs.filter(
            Q(wo_number__icontains=query) | Q(product_code__icontains=query) | Q(product_name__icontains=query)
        )
    if status_filter:
        qs = qs.filter(status=status_filter)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "production/work_order_list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "status_filter": status_filter,
            "statuses": WorkOrder.Status.choices,
            "can_edit": request.user.has_role(*PRODUCTION_EDITORS),
        },
    )


@login_required
def work_order_detail(request, pk):
    wo = get_object_or_404(
        WorkOrder.objects.select_related("line", "line__plant", "program", "supervisor"),
        pk=pk,
    )
    shift_logs = wo.shift_logs.select_related("logged_by").all()
    downtimes = wo.downtime_events.select_related("line", "reported_by").all()
    oee = calculate_oee(shift_logs)

    return render(
        request,
        "production/work_order_detail.html",
        {
            "wo": wo,
            "shift_logs": shift_logs,
            "downtimes": downtimes,
            "oee": oee,
            "can_edit": request.user.has_role(*PRODUCTION_EDITORS),
        },
    )


@role_required(*PRODUCTION_EDITORS)
def work_order_create(request):
    if request.method == "POST":
        form = WorkOrderForm(request.POST)
        if form.is_valid():
            wo = form.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="production",
                object_type="WorkOrder",
                object_id=wo.pk,
                summary=f"Created work order '{wo.wo_number}' ({wo.product_name}).",
                request=request,
            )
            messages.success(request, f"Work order '{wo.wo_number}' created.")
            return redirect("production:work_order_detail", pk=wo.pk)
    else:
        form = WorkOrderForm()

    return render(
        request,
        "production/generic_form.html",
        {"form": form, "title": "New Work Order", "submit_label": "Create Work Order", "back_url": "/production/work-orders/"},
    )


@role_required(*PRODUCTION_EDITORS)
def work_order_update(request, pk):
    wo = get_object_or_404(WorkOrder, pk=pk)
    if request.method == "POST":
        form = WorkOrderForm(request.POST, instance=wo)
        if form.is_valid():
            wo = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="production",
                object_type="WorkOrder",
                object_id=wo.pk,
                summary=f"Updated work order '{wo.wo_number}' ({wo.get_status_display()}).",
                request=request,
            )
            messages.success(request, f"Work order '{wo.wo_number}' updated.")
            return redirect("production:work_order_detail", pk=wo.pk)
    else:
        form = WorkOrderForm(instance=wo)

    return render(
        request,
        "production/generic_form.html",
        {"form": form, "title": f"Edit Work Order — {wo.wo_number}", "submit_label": "Save Changes", "back_url": f"/production/work-orders/{wo.pk}/"},
    )


@role_required(*PRODUCTION_EDITORS)
@require_POST
def work_order_delete(request, pk):
    wo = get_object_or_404(WorkOrder, pk=pk)
    wo_num = wo.wo_number
    wo.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="production",
        object_type="WorkOrder",
        object_id=pk,
        summary=f"Deleted work order '{wo_num}'.",
        request=request,
    )
    messages.success(request, f"Work order '{wo_num}' deleted.")
    return redirect("production:work_order_list")


@role_required(*PRODUCTION_EDITORS)
def plant_create(request):
    if request.method == "POST":
        form = PlantForm(request.POST)
        if form.is_valid():
            plant = form.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="production",
                object_type="Plant",
                object_id=plant.pk,
                summary=f"Created plant '{plant.code} — {plant.name}'.",
                request=request,
            )
            messages.success(request, f"Plant '{plant.name}' created.")
            return redirect("production:overview")
    else:
        form = PlantForm()

    return render(
        request,
        "production/generic_form.html",
        {"form": form, "title": "Add Plant", "submit_label": "Create Plant", "back_url": "/production/"},
    )


@role_required(*PRODUCTION_EDITORS)
def plant_update(request, pk):
    plant = get_object_or_404(Plant, pk=pk)
    if request.method == "POST":
        form = PlantForm(request.POST, instance=plant)
        if form.is_valid():
            plant = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="production",
                object_type="Plant",
                object_id=plant.pk,
                summary=f"Updated plant '{plant.code}'.",
                request=request,
            )
            messages.success(request, f"Plant '{plant.name}' updated.")
            return redirect("production:overview")
    else:
        form = PlantForm(instance=plant)

    return render(
        request,
        "production/generic_form.html",
        {"form": form, "title": f"Edit Plant — {plant.code}", "submit_label": "Save Changes", "back_url": "/production/"},
    )


@role_required(*PRODUCTION_EDITORS)
def line_create(request):
    if request.method == "POST":
        form = ProductionLineForm(request.POST)
        if form.is_valid():
            line = form.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="production",
                object_type="ProductionLine",
                object_id=line.pk,
                summary=f"Created production line '{line.code} — {line.name}'.",
                request=request,
            )
            messages.success(request, f"Line '{line.name}' created.")
            return redirect("production:overview")
    else:
        form = ProductionLineForm()

    return render(
        request,
        "production/generic_form.html",
        {"form": form, "title": "Add Production Line", "submit_label": "Create Line", "back_url": "/production/"},
    )


@role_required(*PRODUCTION_EDITORS)
def line_update(request, pk):
    line = get_object_or_404(ProductionLine, pk=pk)
    if request.method == "POST":
        form = ProductionLineForm(request.POST, instance=line)
        if form.is_valid():
            line = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="production",
                object_type="ProductionLine",
                object_id=line.pk,
                summary=f"Updated line '{line.code}' ({line.get_status_display()}).",
                request=request,
            )
            messages.success(request, f"Line '{line.name}' updated.")
            return redirect("production:overview")
    else:
        form = ProductionLineForm(instance=line)

    return render(
        request,
        "production/generic_form.html",
        {"form": form, "title": f"Edit Line — {line.code}", "submit_label": "Save Changes", "back_url": "/production/"},
    )


@role_required(*PRODUCTION_EDITORS)
@require_POST
def line_delete(request, pk):
    line = get_object_or_404(ProductionLine, pk=pk)
    code = line.code
    try:
        line.delete()
        log_audit(
            action=AuditLog.Action.DELETE,
            module="production",
            object_type="ProductionLine",
            object_id=pk,
            summary=f"Deleted line '{code}'.",
            request=request,
        )
        messages.success(request, f"Line '{code}' deleted.")
    except ProtectedError:
        messages.error(request, f"Cannot delete line '{code}' because work orders reference it.")
    return redirect("production:overview")


@role_required(*PRODUCTION_EDITORS)
def shift_log_create(request, wo_pk):
    wo = get_object_or_404(WorkOrder, pk=wo_pk)
    if request.method == "POST":
        form = ShiftLogForm(request.POST)
        if form.is_valid():
            sl = form.save(commit=False)
            sl.work_order = wo
            sl.logged_by = request.user
            sl.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="production",
                object_type="ShiftLog",
                object_id=sl.pk,
                summary=f"Logged {sl.get_shift_display()} shift for {wo.wo_number} ({sl.good_units} good, {sl.defect_units} defect).",
                request=request,
            )
            messages.success(request, "Shift log recorded.")
            return redirect("production:work_order_detail", pk=wo.pk)
    else:
        form = ShiftLogForm()

    return render(
        request,
        "production/generic_form.html",
        {"form": form, "title": f"Log Shift — {wo.wo_number}", "submit_label": "Save Shift Log", "back_url": f"/production/work-orders/{wo.pk}/"},
    )


@role_required(*PRODUCTION_EDITORS)
@require_POST
def shift_log_delete(request, pk):
    sl = get_object_or_404(ShiftLog.objects.select_related("work_order"), pk=pk)
    wo_pk = sl.work_order.pk
    sl.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="production",
        object_type="ShiftLog",
        object_id=pk,
        summary=f"Deleted shift log #{pk}.",
        request=request,
    )
    messages.success(request, "Shift log deleted.")
    return redirect("production:work_order_detail", pk=wo_pk)


@login_required
def downtime_list(request):
    category_filter = request.GET.get("category", "").strip()
    qs = DowntimeEvent.objects.select_related("line", "work_order", "reported_by").all()
    if category_filter:
        qs = qs.filter(reason_category=category_filter)

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "production/downtime_list.html",
        {
            "page_obj": page_obj,
            "category_filter": category_filter,
            "categories": DowntimeEvent.ReasonCategory.choices,
            "can_edit": request.user.has_role(*PRODUCTION_EDITORS),
        },
    )


@role_required(*PRODUCTION_EDITORS)
def downtime_create(request):
    initial = {}
    if request.GET.get("wo"):
        initial["work_order"] = request.GET.get("wo")
    if request.method == "POST":
        form = DowntimeEventForm(request.POST)
        if form.is_valid():
            dt = form.save(commit=False)
            dt.reported_by = request.user
            dt.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="production",
                object_type="DowntimeEvent",
                object_id=dt.pk,
                summary=f"Logged {dt.duration_minutes}m downtime on {dt.line.code} ({dt.get_reason_category_display()}).",
                request=request,
            )
            messages.success(request, "Downtime event logged.")
            return redirect("production:downtime_list")
    else:
        form = DowntimeEventForm(initial=initial)

    return render(
        request,
        "production/generic_form.html",
        {"form": form, "title": "Log Downtime Event", "submit_label": "Log Downtime", "back_url": "/production/downtime/"},
    )


@role_required(*PRODUCTION_EDITORS)
@require_POST
def downtime_delete(request, pk):
    dt = get_object_or_404(DowntimeEvent, pk=pk)
    dt.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="production",
        object_type="DowntimeEvent",
        object_id=pk,
        summary=f"Deleted downtime event #{pk}.",
        request=request,
    )
    messages.success(request, "Downtime event deleted.")
    return redirect("production:downtime_list")
