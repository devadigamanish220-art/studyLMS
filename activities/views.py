from datetime import date
from django.utils.timezone import localdate, now
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from students.models import Subject
from .models import Distraction, StudySession, Task


def _owned_subject(user, subject_id):
    subject_id = str(subject_id or '').strip()
    if not subject_id.isdigit():
        return None
    return Subject.objects.filter(owner=user, id=int(subject_id)).first()

@login_required
def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, owner=request.user)
    task.completed = not task.completed
    task.save(update_fields=['completed'])
    return JsonResponse({'completed': task.completed})

@login_required
def create_task(request):
    if request.method == 'POST':
        Task.objects.create(
            owner=request.user,
            subject=_owned_subject(request.user, request.POST.get('subject')),
            title=request.POST.get('title', 'New study task'),
            notes=request.POST.get('notes', '').strip(),
            due_date=request.POST.get('due_date') or date.today(),
            priority=request.POST.get('priority', 'medium'),
            estimated_minutes=request.POST.get('minutes') or 45,
        )
    return redirect('dashboard')

@login_required
def create_session(request):
    if request.method == 'POST':
        try:
            minutes = max(1, int(request.POST.get('minutes') or 25))
        except (TypeError, ValueError):
            minutes = 25
        session = StudySession.objects.create(owner=request.user, started_at=now(), subject=_owned_subject(request.user, request.POST.get('subject')), minutes=minutes, note=request.POST.get('note', ''))
        if request.headers.get('Accept') == 'application/json':
            return JsonResponse({'id': session.id, 'minutes': session.minutes})
    return redirect('dashboard')

@login_required
def create_distraction(request):
    if request.method == 'POST':
        try:
            minutes = max(1, int(request.POST.get('minutes') or 5))
        except (TypeError, ValueError):
            minutes = 5
        Distraction.objects.create(owner=request.user, reason=request.POST.get('reason', 'Unplanned interruption'), minutes=minutes)
    return redirect('dashboard')
