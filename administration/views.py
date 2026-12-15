from functools import wraps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.utils.timezone import localdate

from activities.models import Task
from students.models import Subject
from .models import GuidanceNote

User = get_user_model()

def staff_only(view):
    @wraps(view)
    @login_required
    def wrapped(request, *args, **kwargs):
        if request.user.role not in {'faculty', 'admin'}:
            messages.error(request, 'Faculty or admin access is required.')
            return redirect('dashboard')
        return view(request, *args, **kwargs)
    return wrapped

@staff_only
def management_dashboard(request):
    students = User.objects.filter(role='student').annotate(
        task_total=Count('tasks', distinct=True),
        task_done=Count('tasks', filter=Q(tasks__completed=True), distinct=True),
    ).order_by('username')
    subjects = Subject.objects.all().order_by('name')
    if request.method == 'POST':
        action = request.POST.get('action')
        student = User.objects.get(id=request.POST['student'], role='student')
        if action == 'assign_task':
            Task.objects.create(owner=student, assigned_by=request.user, subject_id=request.POST.get('subject') or None, title=request.POST['title'], due_date=request.POST.get('due_date') or localdate(), priority=request.POST.get('priority', 'medium'), estimated_minutes=request.POST.get('minutes') or 45)
            messages.success(request, f'Task assigned to {student.username}.')
        elif action == 'add_note':
            GuidanceNote.objects.create(author=request.user, student=student, subject_id=request.POST.get('subject') or None, body=request.POST['body'])
            messages.success(request, f'Guidance note added for {student.username}.')
        return redirect('management_dashboard')
    return render(request, 'management.html', {
        'students': students, 'subjects': subjects,
        'recent_tasks': Task.objects.filter(assigned_by__isnull=False).select_related('owner', 'assigned_by', 'subject')[:8],
        'notes': GuidanceNote.objects.select_related('student', 'author', 'subject')[:6],
        'student_count': students.count(), 'task_count': Task.objects.count(),
        'completion_count': Task.objects.filter(completed=True).count(),
    })
