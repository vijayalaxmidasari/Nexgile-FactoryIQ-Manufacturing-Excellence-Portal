"""Views for Module 1: Program / Project Tracking."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import AuditLog, Notification, User
from apps.accounts.permissions import role_required
from apps.accounts.services import create_notification, log_audit

from .forms import MilestoneForm, ProgramForm, ProgramRiskForm, ProjectTaskForm
from .models import Milestone, Program, ProgramRisk, ProjectTask
from .services import recalculate_program_progress

PROGRAM_EDITORS = (User.Role.ADMIN, User.Role.PROJECT_MANAGER)


@login_required
def program_list(request):
    """Portfolio list with KPI summary and search/filter controls."""
    query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    phase_filter = request.GET.get("phase", "").strip()

    qs = Program.objects.select_related("manager").all()
    if query:
        qs = qs.filter(Q(code__icontains=query) | Q(name__icontains=query) | Q(customer_name__icontains=query))
    if status_filter:
        qs = qs.filter(status=status_filter)
    if phase_filter:
        qs = qs.filter(phase=phase_filter)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    all_programs = Program.objects.all()
    kpis = {
        "total": all_programs.count(),
        "on_track": all_programs.filter(status=Program.Status.ON_TRACK).count(),
        "at_risk": all_programs.filter(status__in=[Program.Status.AT_RISK, Program.Status.DELAYED]).count(),
        "overdue_milestones": Milestone.objects.exclude(status=Milestone.Status.COMPLETED)
        .filter(due_date__lt=timezone.localdate())
        .count(),
    }

    return render(
        request,
        "programs/program_list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "status_filter": status_filter,
            "phase_filter": phase_filter,
            "statuses": Program.Status.choices,
            "phases": Program.Phase.choices,
            "kpis": kpis,
            "can_edit": request.user.has_role(*PROGRAM_EDITORS),
        },
    )


@login_required
def program_detail(request, pk):
    """Program detail page with Overview, Milestones, Tasks, and Risks."""
    program = get_object_or_404(Program.objects.select_related("manager", "created_by"), pk=pk)
    milestones = program.milestones.select_related("owner").all()
    tasks = program.tasks.select_related("assignee", "milestone").all()
    risks = program.risks.select_related("owner").all()
    active_tab = request.GET.get("tab", "overview")

    return render(
        request,
        "programs/program_detail.html",
        {
            "program": program,
            "milestones": milestones,
            "tasks": tasks,
            "risks": risks,
            "active_tab": active_tab,
            "can_edit": request.user.has_role(*PROGRAM_EDITORS),
        },
    )


@role_required(*PROGRAM_EDITORS)
def program_create(request):
    if request.method == "POST":
        form = ProgramForm(request.POST)
        if form.is_valid():
            program = form.save(commit=False)
            program.created_by = request.user
            program.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="programs",
                object_type="Program",
                object_id=program.pk,
                summary=f"Created program '{program.code} — {program.name}'.",
                request=request,
            )
            messages.success(request, f"Program '{program.code}' created successfully.")
            return redirect("programs:program_detail", pk=program.pk)
    else:
        form = ProgramForm()

    return render(
        request,
        "programs/generic_form.html",
        {
            "form": form,
            "title": "New Program",
            "submit_label": "Create Program",
            "back_url": redirect("programs:program_list").url,
        },
    )


@role_required(*PROGRAM_EDITORS)
def program_update(request, pk):
    program = get_object_or_404(Program, pk=pk)
    if request.method == "POST":
        form = ProgramForm(request.POST, instance=program)
        if form.is_valid():
            program = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="programs",
                object_type="Program",
                object_id=program.pk,
                summary=f"Updated program '{program.code}' (Status: {program.get_status_display()}).",
                request=request,
            )
            messages.success(request, f"Program '{program.code}' updated.")
            return redirect("programs:program_detail", pk=program.pk)
    else:
        form = ProgramForm(instance=program)

    return render(
        request,
        "programs/generic_form.html",
        {
            "form": form,
            "title": f"Edit Program — {program.code}",
            "submit_label": "Save Changes",
            "back_url": f"/programs/{program.pk}/",
        },
    )


@role_required(*PROGRAM_EDITORS)
@require_POST
def program_delete(request, pk):
    program = get_object_or_404(Program, pk=pk)
    label = f"{program.code} — {program.name}"
    program.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="programs",
        object_type="Program",
        object_id=pk,
        summary=f"Deleted program '{label}'.",
        request=request,
    )
    messages.success(request, f"Program '{label}' deleted.")
    return redirect("programs:program_list")


@role_required(*PROGRAM_EDITORS)
def milestone_create(request, program_pk):
    program = get_object_or_404(Program, pk=program_pk)
    if request.method == "POST":
        form = MilestoneForm(request.POST)
        if form.is_valid():
            ms = form.save(commit=False)
            ms.program = program
            ms.save()
            recalculate_program_progress(program)
            log_audit(
                action=AuditLog.Action.CREATE,
                module="programs",
                object_type="Milestone",
                object_id=ms.pk,
                summary=f"Added milestone '{ms.title}' to {program.code}.",
                request=request,
            )
            messages.success(request, "Milestone added.")
            return redirect(f"/programs/{program.pk}/?tab=milestones")
    else:
        form = MilestoneForm()

    return render(
        request,
        "programs/generic_form.html",
        {
            "form": form,
            "title": f"Add Milestone — {program.code}",
            "submit_label": "Add Milestone",
            "back_url": f"/programs/{program.pk}/?tab=milestones",
        },
    )


@role_required(*PROGRAM_EDITORS)
def milestone_update(request, pk):
    ms = get_object_or_404(Milestone.objects.select_related("program"), pk=pk)
    if request.method == "POST":
        form = MilestoneForm(request.POST, instance=ms)
        if form.is_valid():
            ms = form.save()
            recalculate_program_progress(ms.program)
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="programs",
                object_type="Milestone",
                object_id=ms.pk,
                summary=f"Updated milestone '{ms.title}' ({ms.get_status_display()}).",
                request=request,
            )
            messages.success(request, "Milestone updated.")
            return redirect(f"/programs/{ms.program.pk}/?tab=milestones")
    else:
        form = MilestoneForm(instance=ms)

    return render(
        request,
        "programs/generic_form.html",
        {
            "form": form,
            "title": f"Edit Milestone — {ms.program.code}",
            "submit_label": "Save Changes",
            "back_url": f"/programs/{ms.program.pk}/?tab=milestones",
        },
    )


@role_required(*PROGRAM_EDITORS)
@require_POST
def milestone_delete(request, pk):
    ms = get_object_or_404(Milestone.objects.select_related("program"), pk=pk)
    program = ms.program
    title = ms.title
    ms.delete()
    recalculate_program_progress(program)
    log_audit(
        action=AuditLog.Action.DELETE,
        module="programs",
        object_type="Milestone",
        object_id=pk,
        summary=f"Deleted milestone '{title}' from {program.code}.",
        request=request,
    )
    messages.success(request, f"Milestone '{title}' deleted.")
    return redirect(f"/programs/{program.pk}/?tab=milestones")


@role_required(*PROGRAM_EDITORS)
def task_create(request, program_pk):
    program = get_object_or_404(Program, pk=program_pk)
    if request.method == "POST":
        form = ProjectTaskForm(request.POST, program=program)
        if form.is_valid():
            task = form.save(commit=False)
            task.program = program
            task.save()
            recalculate_program_progress(program)
            if task.assignee and task.assignee != request.user:
                create_notification(
                    recipient=task.assignee,
                    title=f"New Task Assigned: {task.title}",
                    message=f"You were assigned a task in program {program.code} ({program.name}).",
                    category=Notification.Category.PROGRAM,
                    severity=Notification.Severity.INFO,
                    link_url=f"/programs/{program.pk}/?tab=tasks",
                )
            log_audit(
                action=AuditLog.Action.CREATE,
                module="programs",
                object_type="ProjectTask",
                object_id=task.pk,
                summary=f"Created task '{task.title}' in {program.code}.",
                request=request,
            )
            messages.success(request, "Task created.")
            return redirect(f"/programs/{program.pk}/?tab=tasks")
    else:
        form = ProjectTaskForm(program=program)

    return render(
        request,
        "programs/generic_form.html",
        {
            "form": form,
            "title": f"Add Task — {program.code}",
            "submit_label": "Add Task",
            "back_url": f"/programs/{program.pk}/?tab=tasks",
        },
    )


@role_required(*PROGRAM_EDITORS)
def task_update(request, pk):
    task = get_object_or_404(ProjectTask.objects.select_related("program"), pk=pk)
    previous_assignee_id = task.assignee_id
    if request.method == "POST":
        form = ProjectTaskForm(request.POST, instance=task, program=task.program)
        if form.is_valid():
            task = form.save()
            recalculate_program_progress(task.program)
            if task.assignee and task.assignee_id != previous_assignee_id and task.assignee != request.user:
                create_notification(
                    recipient=task.assignee,
                    title=f"Task Assigned: {task.title}",
                    message=f"You were assigned to task '{task.title}' in {task.program.code}.",
                    category=Notification.Category.PROGRAM,
                    severity=Notification.Severity.INFO,
                    link_url=f"/programs/{task.program.pk}/?tab=tasks",
                )
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="programs",
                object_type="ProjectTask",
                object_id=task.pk,
                summary=f"Updated task '{task.title}' ({task.get_status_display()}).",
                request=request,
            )
            messages.success(request, "Task updated.")
            return redirect(f"/programs/{task.program.pk}/?tab=tasks")
    else:
        form = ProjectTaskForm(instance=task, program=task.program)

    return render(
        request,
        "programs/generic_form.html",
        {
            "form": form,
            "title": f"Edit Task — {task.program.code}",
            "submit_label": "Save Changes",
            "back_url": f"/programs/{task.program.pk}/?tab=tasks",
        },
    )


@role_required(*PROGRAM_EDITORS)
@require_POST
def task_delete(request, pk):
    task = get_object_or_404(ProjectTask.objects.select_related("program"), pk=pk)
    program = task.program
    title = task.title
    task.delete()
    recalculate_program_progress(program)
    log_audit(
        action=AuditLog.Action.DELETE,
        module="programs",
        object_type="ProjectTask",
        object_id=pk,
        summary=f"Deleted task '{title}' from {program.code}.",
        request=request,
    )
    messages.success(request, f"Task '{title}' deleted.")
    return redirect(f"/programs/{program.pk}/?tab=tasks")


@role_required(*PROGRAM_EDITORS)
def risk_create(request, program_pk):
    program = get_object_or_404(Program, pk=program_pk)
    if request.method == "POST":
        form = ProgramRiskForm(request.POST)
        if form.is_valid():
            risk = form.save(commit=False)
            risk.program = program
            risk.save()
            log_audit(
                action=AuditLog.Action.CREATE,
                module="programs",
                object_type="ProgramRisk",
                object_id=risk.pk,
                summary=f"Logged {risk.get_severity_display()} risk '{risk.title}' in {program.code}.",
                request=request,
            )
            if risk.severity in (ProgramRisk.Severity.HIGH, ProgramRisk.Severity.CRITICAL) and risk.owner and risk.owner != request.user:
                create_notification(
                    recipient=risk.owner,
                    title=f"High Risk Logged: {risk.title}",
                    message=f"A {risk.get_severity_display()} risk was logged for {program.code}.",
                    category=Notification.Category.PROGRAM,
                    severity=Notification.Severity.WARNING,
                    link_url=f"/programs/{program.pk}/?tab=risks",
                )
            messages.success(request, "Risk logged.")
            return redirect(f"/programs/{program.pk}/?tab=risks")
    else:
        form = ProgramRiskForm()

    return render(
        request,
        "programs/generic_form.html",
        {
            "form": form,
            "title": f"Log Risk — {program.code}",
            "submit_label": "Log Risk",
            "back_url": f"/programs/{program.pk}/?tab=risks",
        },
    )


@role_required(*PROGRAM_EDITORS)
def risk_update(request, pk):
    risk = get_object_or_404(ProgramRisk.objects.select_related("program"), pk=pk)
    if request.method == "POST":
        form = ProgramRiskForm(request.POST, instance=risk)
        if form.is_valid():
            risk = form.save()
            log_audit(
                action=AuditLog.Action.UPDATE,
                module="programs",
                object_type="ProgramRisk",
                object_id=risk.pk,
                summary=f"Updated risk '{risk.title}' ({risk.get_status_display()}).",
                request=request,
            )
            messages.success(request, "Risk updated.")
            return redirect(f"/programs/{risk.program.pk}/?tab=risks")
    else:
        form = ProgramRiskForm(instance=risk)

    return render(
        request,
        "programs/generic_form.html",
        {
            "form": form,
            "title": f"Edit Risk — {risk.program.code}",
            "submit_label": "Save Changes",
            "back_url": f"/programs/{risk.program.pk}/?tab=risks",
        },
    )


@role_required(*PROGRAM_EDITORS)
@require_POST
def risk_delete(request, pk):
    risk = get_object_or_404(ProgramRisk.objects.select_related("program"), pk=pk)
    program = risk.program
    title = risk.title
    risk.delete()
    log_audit(
        action=AuditLog.Action.DELETE,
        module="programs",
        object_type="ProgramRisk",
        object_id=pk,
        summary=f"Deleted risk '{title}' from {program.code}.",
        request=request,
    )
    messages.success(request, f"Risk '{title}' deleted.")
    return redirect(f"/programs/{program.pk}/?tab=risks")
