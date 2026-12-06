from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import TaskForm
from .models import Task


@login_required
def dashboard(request, pk=None):
    user_tasks = Task.objects.filter(user=request.user)
    editing = get_object_or_404(user_tasks, pk=pk) if pk else None

    if request.method == "POST":
        form = TaskForm(request.POST, instance=editing)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            return redirect("dashboard")
    else:
        form = TaskForm(instance=editing)

    stats = user_tasks.aggregate(
        total=Count("id"),
        completed=Count("id", filter=Q(status=Task.Status.COMPLETED)),
        incomplete=Count("id", filter=Q(status=Task.Status.INCOMPLETE)),
        pending=Count("id", filter=Q(status=Task.Status.PENDING)),
    )
    progress = round(stats["completed"] * 100 / stats["total"]) if stats["total"] else 0

    current = request.GET.get("status", "")
    tasks = user_tasks
    if current in Task.Status.values:
        tasks = user_tasks.filter(status=current)
    else:
        current = ""

    return render(request, "dashboard.html", {
        "form": form, "editing": editing, "tasks": tasks,
        "stats": stats, "progress": progress, "current": current,
    })


@login_required
@require_POST
def task_toggle(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    task.status = (Task.Status.PENDING if task.status == Task.Status.COMPLETED
                   else Task.Status.COMPLETED)
    task.save(update_fields=["status", "updated_at"])
    return redirect("dashboard")


@login_required
@require_POST
def task_delete(request, pk):
    get_object_or_404(Task, pk=pk, user=request.user).delete()
    return redirect("dashboard")