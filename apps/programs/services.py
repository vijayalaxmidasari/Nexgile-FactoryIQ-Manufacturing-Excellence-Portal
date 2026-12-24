"""Business logic helpers for Program / Project Tracking."""
from .models import Milestone, Program, ProjectTask


def recalculate_program_progress(program: Program) -> int:
    """
    Compute program completion % from completed milestones and tasks.
    Uses milestones when available (weighted 60%) plus tasks (40%), or whichever exists.
    """
    ms_total = program.milestones.count()
    ms_done = program.milestones.filter(status=Milestone.Status.COMPLETED).count()
    task_total = program.tasks.count()
    task_done = program.tasks.filter(status=ProjectTask.Status.DONE).count()

    if ms_total and task_total:
        progress = round(((ms_done / ms_total) * 60) + ((task_done / task_total) * 40))
    elif ms_total:
        progress = round((ms_done / ms_total) * 100)
    elif task_total:
        progress = round((task_done / task_total) * 100)
    else:
        return program.progress_pct

    progress = max(0, min(100, int(progress)))
    if program.progress_pct != progress:
        program.progress_pct = progress
        program.save(update_fields=["progress_pct", "updated_at"])
    return progress
