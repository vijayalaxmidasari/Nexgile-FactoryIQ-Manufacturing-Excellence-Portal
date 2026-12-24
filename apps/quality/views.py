"""Views for Module 3: Quality Management & Compliance."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import AuditLog, Notification, User
from apps.accounts.permissions import role_required
from apps.accounts.services import create_notification, log_audit, notify_roles

from .forms import CAPAActionForm, ComplianceRecordForm, NonConformanceForm, QualityInspectionForm
from .models import CAPAAction, ComplianceRecord, NonConformance, QualityInspection
from .services import calculate_fpy, expiring_compliance_count

QUALITY_MANAGERS = (User.Role.ADMIN, User.Role.QUALITY_MANAGER)
NCR_CREATORS = (
    User.Role.ADMIN,
    User.Role.QUALITY_MANAGER,
    User.Role.PRODUCTION_MANAGER,
    User.Role.SERVICE_MANAGER,
)


@login_required
def overview(request):
    kpis = {
        "fpy": calculate_fpy(),
        "open_ncrs": NonConformance.objects.exclude(status=NonConformance.Status.CLOSED).count(),
        "overdue_capas": CAPAAction.objects.exclude(
            status__in=[CAPAAction.Status.VERIFIED, CAPAAction.Status.CLOSED]
        )
        .filter(due_date__lt=timezone.localdate())
        .count(),
        "expiring_compliance": expiring_compliance_count(30),
    }
    recent_inspections = QualityInspection.objects.select_related("work_order", "inspector")[:6]
    open_ncrs = NonConformance.objects.select_related("work_order", "assigned_to").exclude(
        status=NonConformance.Status.CLOSED
    )[:6]
    compliance_records = ComplianceRecord.objects.all()[:6]

    return render(
        request,
        "quality/overview.html",
        {
            "kpis": kpis,
            "recent_inspections": recent_inspections,
            "open_ncrs": open_ncrs,
            "compliance_records": compliance_records,
            "can_manage": request.user.has_role(*QUALITY_MANAGERS),
            "can_log_ncr": request.user.has_role(*NCR_CREATORS),
        },
    )


@login_required
def inspection_list(request):
    result_filter = request.GET.get("result", "").strip()
    qs = QualityInspection.objects.select_related("work_order", "inspector").all()
    if result_filter:
        qs = qs.filter(result=result_filter)
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))

    return render(
        request,
        "quality/inspection_list.html",
        {
            "page_obj": page_obj,
            "status_filter": result_filter,
            "results": QualityInspection.Result.choices,
            "can_manage": request.user.has_role(*QUALITY_MANAGERS),
        },
    )


@role_required(*QUALITY_MANAGERS)
def inspection_create(request):
    if request.method == "POST":
        form = QualityInspectionForm(request.POST)
        if form.is_valid():
            ins = form.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="quality",
                object_type="QualityInspection",
                object_id=ins.pk,
                summary=f"Recorded inspection '{ins.inspection_code}' ({ins.get_result_display()}).",
                request=request,
            )
            messages.success(request, f"Inspection '{ins.inspection_code}' recorded.")
            return redirect("quality:inspection_list")
    else:
        form = QualityInspectionForm(initial={"inspector": request.user})
    return render(
        request,
        "quality/generic_form.html",
        {"form": form, "title": "New Quality Inspection", "submit_label": "Save Inspection", "back_url": "/quality/inspections/"},
    )


@role_required(*QUALITY_MANAGERS)
def inspection_update(request, pk):
    ins = get_object_or_404(QualityInspection, pk=pk)
    if request.method == "POST":
        form = QualityInspectionForm(request.POST, instance=ins)
        if form.is_valid():
            ins = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="quality",
                object_type="QualityInspection",
                object_id=ins.pk,
                summary=f"Updated inspection '{ins.inspection_code}'.",
                request=request,
            )
            messages.success(request, "Inspection updated.")
            return redirect("quality:inspection_list")
    else:
        form = QualityInspectionForm(instance=ins)
    return render(
        request,
        "quality/generic_form.html",
        {"form": form, "title": f"Edit Inspection — {ins.inspection_code}", "submit_label": "Save Changes", "back_url": "/quality/inspections/"},
    )


@role_required(*QUALITY_MANAGERS)
@require_POST
def inspection_delete(request, pk):
    ins = get_object_or_404(QualityInspection, pk=pk)
    code = ins.inspection_code
    ins.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="quality",
        object_type="QualityInspection",
        object_id=pk,
        summary=f"Deleted inspection '{code}'.",
        request=request,
    )
    messages.success(request, f"Inspection '{code}' deleted.")
    return redirect("quality:inspection_list")


@login_required
def ncr_list(request):
    query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    qs = NonConformance.objects.select_related("work_order", "assigned_to", "reported_by").all()
    if query:
        qs = qs.filter(Q(ncr_number__icontains=query) | Q(title__icontains=query))
    if status_filter:
        qs = qs.filter(status=status_filter)
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))

    return render(
        request,
        "quality/ncr_list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "status_filter": status_filter,
            "statuses": NonConformance.Status.choices,
            "can_manage": request.user.has_role(*QUALITY_MANAGERS),
            "can_log_ncr": request.user.has_role(*NCR_CREATORS),
        },
    )


@login_required
def ncr_detail(request, pk):
    ncr = get_object_or_404(
        NonConformance.objects.select_related("work_order", "inspection", "reported_by", "assigned_to"),
        pk=pk,
    )
    capas = ncr.capa_actions.select_related("owner").all()
    return render(
        request,
        "quality/ncr_detail.html",
        {"ncr": ncr, "capas": capas, "can_manage": request.user.has_role(*QUALITY_MANAGERS)},
    )


@role_required(*NCR_CREATORS)
def ncr_create(request):
    if request.method == "POST":
        form = NonConformanceForm(request.POST)
        if form.is_valid():
            ncr = form.save(commit=False)
            ncr.reported_by = request.user
            ncr.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="quality",
                object_type="NonConformance",
                object_id=ncr.pk,
                summary=f"Logged {ncr.get_severity_display()} NCR '{ncr.ncr_number} — {ncr.title}'.",
                request=request,
            )
            if ncr.severity == NonConformance.Severity.CRITICAL:
                notify_roles(
                    QUALITY_MANAGERS,
                    title=f"CRITICAL NCR: {ncr.ncr_number}",
                    message=ncr.title,
                    category=Notification.Category.QUALITY,
                    severity=Notification.Severity.CRITICAL,
                    link_url=f"/quality/ncr/{ncr.pk}/",
                    exclude_user_id=request.user.pk,
                )
            messages.success(request, f"NCR '{ncr.ncr_number}' logged.")
            return redirect("quality:ncr_detail", pk=ncr.pk)
    else:
        form = NonConformanceForm()
    return render(
        request,
        "quality/generic_form.html",
        {"form": form, "title": "Log Non-Conformance (NCR)", "submit_label": "Submit NCR", "back_url": "/quality/ncr/"},
    )


@role_required(*QUALITY_MANAGERS)
def ncr_update(request, pk):
    ncr = get_object_or_404(NonConformance, pk=pk)
    if request.method == "POST":
        form = NonConformanceForm(request.POST, instance=ncr)
        if form.is_valid():
            ncr = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="quality",
                object_type="NonConformance",
                object_id=ncr.pk,
                summary=f"Updated NCR '{ncr.ncr_number}' ({ncr.get_status_display()}).",
                request=request,
            )
            messages.success(request, "NCR updated.")
            return redirect("quality:ncr_detail", pk=ncr.pk)
    else:
        form = NonConformanceForm(instance=ncr)
    return render(
        request,
        "quality/generic_form.html",
        {"form": form, "title": f"Edit NCR — {ncr.ncr_number}", "submit_label": "Save Changes", "back_url": f"/quality/ncr/{ncr.pk}/"},
    )


@role_required(*QUALITY_MANAGERS)
@require_POST
def ncr_delete(request, pk):
    ncr = get_object_or_404(NonConformance, pk=pk)
    num = ncr.ncr_number
    ncr.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="quality",
        object_type="NonConformance",
        object_id=pk,
        summary=f"Deleted NCR '{num}'.",
        request=request,
    )
    messages.success(request, f"NCR '{num}' deleted.")
    return redirect("quality:ncr_list")


@role_required(*QUALITY_MANAGERS)
def capa_create(request, ncr_pk):
    ncr = get_object_or_404(NonConformance, pk=ncr_pk)
    if request.method == "POST":
        form = CAPAActionForm(request.POST)
        if form.is_valid():
            capa = form.save(commit=False)
            capa.ncr = ncr
            capa.save()
            if capa.owner and capa.owner != request.user:
                create_notification(
                    recipient=capa.owner,
                    title=f"CAPA Assigned: {capa.capa_number}",
                    message=f"You own a {capa.get_action_type_display()} action for {ncr.ncr_number}.",
                    category=Notification.Category.QUALITY,
                    severity=Notification.Severity.WARNING,
                    link_url=f"/quality/ncr/{ncr.pk}/",
                )
            log_audit(
                action=AuditLog.Action.CREATE,
                module="quality",
                object_type="CAPAAction",
                object_id=capa.pk,
                summary=f"Created CAPA '{capa.capa_number}' for {ncr.ncr_number}.",
                request=request,
            )
            messages.success(request, f"CAPA '{capa.capa_number}' added.")
            return redirect("quality:ncr_detail", pk=ncr.pk)
    else:
        form = CAPAActionForm()
    return render(
        request,
        "quality/generic_form.html",
        {"form": form, "title": f"Add CAPA — {ncr.ncr_number}", "submit_label": "Add CAPA", "back_url": f"/quality/ncr/{ncr.pk}/"},
    )


@role_required(*QUALITY_MANAGERS)
def capa_update(request, pk):
    capa = get_object_or_404(CAPAAction.objects.select_related("ncr"), pk=pk)
    if request.method == "POST":
        form = CAPAActionForm(request.POST, instance=capa)
        if form.is_valid():
            capa = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="quality",
                object_type="CAPAAction",
                object_id=capa.pk,
                summary=f"Updated CAPA '{capa.capa_number}' ({capa.get_status_display()}).",
                request=request,
            )
            messages.success(request, "CAPA updated.")
            return redirect("quality:ncr_detail", pk=capa.ncr.pk)
    else:
        form = CAPAActionForm(instance=capa)
    return render(
        request,
        "quality/generic_form.html",
        {"form": form, "title": f"Edit CAPA — {capa.capa_number}", "submit_label": "Save Changes", "back_url": f"/quality/ncr/{capa.ncr.pk}/"},
    )


@role_required(*QUALITY_MANAGERS)
@require_POST
def capa_delete(request, pk):
    capa = get_object_or_404(CAPAAction.objects.select_related("ncr"), pk=pk)
    ncr_pk = capa.ncr.pk
    num = capa.capa_number
    capa.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="quality",
        object_type="CAPAAction",
        object_id=pk,
        summary=f"Deleted CAPA '{num}'.",
        request=request,
    )
    messages.success(request, f"CAPA '{num}' deleted.")
    return redirect("quality:ncr_detail", pk=ncr_pk)


@login_required
def compliance_list(request):
    status_filter = request.GET.get("status", "").strip()
    qs = ComplianceRecord.objects.all()
    if status_filter:
        qs = qs.filter(status=status_filter)
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))

    return render(
        request,
        "quality/compliance_list.html",
        {
            "page_obj": page_obj,
            "status_filter": status_filter,
            "statuses": ComplianceRecord.Status.choices,
            "can_manage": request.user.has_role(*QUALITY_MANAGERS),
        },
    )


@role_required(*QUALITY_MANAGERS)
def compliance_create(request):
    if request.method == "POST":
        form = ComplianceRecordForm(request.POST)
        if form.is_valid():
            rec = form.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="quality",
                object_type="ComplianceRecord",
                object_id=rec.pk,
                summary=f"Added compliance record '{rec.standard_name}'.",
                request=request,
            )
            messages.success(request, "Compliance record added.")
            return redirect("quality:compliance_list")
    else:
        form = ComplianceRecordForm()
    return render(
        request,
        "quality/generic_form.html",
        {"form": form, "title": "Add Compliance Record", "submit_label": "Save Record", "back_url": "/quality/compliance/"},
    )


@role_required(*QUALITY_MANAGERS)
def compliance_update(request, pk):
    rec = get_object_or_404(ComplianceRecord, pk=pk)
    if request.method == "POST":
        form = ComplianceRecordForm(request.POST, instance=rec)
        if form.is_valid():
            rec = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="quality",
                object_type="ComplianceRecord",
                object_id=rec.pk,
                summary=f"Updated compliance record '{rec.standard_name}'.",
                request=request,
            )
            messages.success(request, "Compliance record updated.")
            return redirect("quality:compliance_list")
    else:
        form = ComplianceRecordForm(instance=rec)
    return render(
        request,
        "quality/generic_form.html",
        {"form": form, "title": f"Edit Compliance — {rec.standard_name}", "submit_label": "Save Changes", "back_url": "/quality/compliance/"},
    )


@role_required(*QUALITY_MANAGERS)
@require_POST
def compliance_delete(request, pk):
    rec = get_object_or_404(ComplianceRecord, pk=pk)
    name = rec.standard_name
    rec.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="quality",
        object_type="ComplianceRecord",
        object_id=pk,
        summary=f"Deleted compliance record '{name}'.",
        request=request,
    )
    messages.success(request, f"Compliance record '{name}' deleted.")
    return redirect("quality:compliance_list")
