from datetime import date
from django.utils.timezone import localdate, now
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from .models import StudySession, Task

@login_required
def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    task.completed = not task.completed
    task.save(update_fields=['completed'])
    return JsonResponse({'completed': task.completed})

@login_required
def create_task(request):
    if request.method == 'POST':
        Task.objects.create(owner=request.user, title=request.POST.get('title', 'New study task'), due_date=request.POST.get('due_date') or date.today(), priority=request.POST.get('priority', 'medium'), estimated_minutes=request.POST.get('minutes') or 45)
    return redirect('dashboard')

@login_required
def create_session(request):
    if request.method == 'POST':
        StudySession.objects.create(owner=request.user, started_at=now(), subject_id=request.POST.get('subject') or None, minutes=request.POST.get('minutes') or 25, note=request.POST.get('note', ''))
    return redirect('dashboard')
