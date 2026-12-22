import logging
from io import BytesIO

logger = logging.getLogger(__name__)

from datetime import date, timedelta
from django.contrib.auth import login, logout
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django import forms
from django.db.models import Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.timezone import localdate
from django_ratelimit.decorators import ratelimit
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from django.shortcuts import redirect, render
from activities.models import Distraction, Reminder, StudyPlan, StudySession, Task
from activities.views import _owned_subject
from analytics.models import Goal
from students.models import Subject
from .assistant import generate_answer

class SignupForm(forms.Form):
    username = forms.CharField(max_length=150)
    email = forms.EmailField(required=False, help_text='Optional: used only for verification and password reset.')
    password1 = forms.CharField(widget=forms.PasswordInput, label='Password')
    password2 = forms.CharField(widget=forms.PasswordInput, label='Password confirmation')

    def clean_username(self):
        username = self.cleaned_data['username']
        if get_user_model().objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('That username is already taken.')
        return username

    def clean(self):
        data = super().clean()
        if data.get('password1') and data.get('password1') != data.get('password2'):
            raise forms.ValidationError('Passwords do not match.')
        return data

def _seed_user(user):
    if Subject.objects.filter(owner=user).exists():
        return
    subjects = [
        Subject.objects.create(owner=user, name='Data Structures', color='#ffb84d', target_hours=18),
        Subject.objects.create(owner=user, name='System Design', color='#7c6cf2', target_hours=12),
        Subject.objects.create(owner=user, name='React & Frontend', color='#23c7b7', target_hours=15),
    ]
    today = date.today()
    Task.objects.bulk_create([
        Task(owner=user, subject=subjects[0], title='Revise graph algorithms', due_date=today, priority='high', estimated_minutes=50),
        Task(owner=user, subject=subjects[1], title='Design URL shortener', due_date=today + timedelta(days=1), priority='medium', estimated_minutes=45),
        Task(owner=user, subject=subjects[2], title='Build dashboard cards', due_date=today + timedelta(days=2), priority='low', estimated_minutes=60),
    ])
    Goal.objects.create(owner=user, title='Complete interview preparation', progress=68, target=100, deadline=today + timedelta(days=21))

def landing(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'landing.html')

@login_required
def dashboard(request):
    _seed_user(request.user)
    tasks = Task.objects.filter(owner=request.user).select_related('subject')
    sessions = StudySession.objects.filter(owner=request.user).select_related('subject')
    today_distractions = Distraction.objects.filter(owner=request.user, created_at__date=localdate())
    return render(request, 'dashboard.html', {
        'tasks': tasks[:6], 'subjects': Subject.objects.filter(owner=request.user),
        'goal': Goal.objects.filter(owner=request.user).first(),
        'total_minutes': sessions.aggregate(total=Sum('minutes'))['total'] or 0,
        'completed_count': tasks.filter(completed=True).count(), 'task_count': tasks.count(),
        'session_count': sessions.count(),
        'today': localdate(),
        'unread_count': Reminder.objects.filter(owner=request.user, read=False).count(),
        'distraction_minutes': today_distractions.aggregate(total=Sum('minutes'))['total'] or 0,
    })

@login_required
def tasks_page(request):
    _seed_user(request.user)
    tasks = Task.objects.filter(owner=request.user).select_related('subject')
    if request.method == 'POST':
        raw_subject = request.POST.get('subject')
        selected_subject = None
        if raw_subject and raw_subject.strip():
            selected_subject = _owned_subject(request.user, raw_subject)
        owner_id = get_user_model().objects.filter(
            username=str(request.user)
        ).values_list('pk', flat=True).first()
        Task.objects.create(
            owner_id=owner_id,
            subject=selected_subject,
            title=request.POST.get('title', 'New study task'),
            notes=request.POST.get('notes', '').strip(),
            due_date=request.POST.get('due_date') or localdate(),
            priority=request.POST.get('priority', 'medium'),
            estimated_minutes=request.POST.get('minutes') or 45,
        )
        return redirect('tasks')
    return render(request, 'tasks.html', {'tasks': tasks, 'subjects': Subject.objects.filter(owner=request.user), 'today': localdate()})

@login_required
def subjects_page(request):
    _seed_user(request.user)
    if request.method == 'POST':
        Subject.objects.create(owner=request.user, name=request.POST.get('name', 'New subject'), color=request.POST.get('color', '#ffb84d'), target_hours=request.POST.get('target_hours') or 10)
        return redirect('subjects')
    return render(request, 'subjects.html', {'subjects': Subject.objects.filter(owner=request.user)})

@login_required
def sessions_page(request):
    _seed_user(request.user)
    if request.method == 'POST':
        StudySession.objects.create(owner=request.user, started_at=localdate(), subject_id=request.POST.get('subject') or None, minutes=request.POST.get('minutes') or 25, note=request.POST.get('note', ''))
        return redirect('sessions')
    sessions = StudySession.objects.filter(owner=request.user).select_related('subject')
    return render(request, 'sessions.html', {'sessions': sessions, 'subjects': Subject.objects.filter(owner=request.user)})

@login_required
def progress_page(request):
    _seed_user(request.user)
    subjects = Subject.objects.filter(owner=request.user)
    subject_stats = []
    for subject in subjects:
        minutes = StudySession.objects.filter(owner=request.user, subject=subject).aggregate(total=Sum('minutes'))['total'] or 0
        completed = Task.objects.filter(owner=request.user, subject=subject, completed=True).count()
        total = Task.objects.filter(owner=request.user, subject=subject).count()
        subject_stats.append({'subject': subject, 'minutes': minutes, 'completed': completed, 'total': total})
    chart = []
    for offset in range(6, -1, -1):
        day = localdate() - timedelta(days=offset)
        minutes = StudySession.objects.filter(owner=request.user, started_at__date=day).aggregate(total=Sum('minutes'))['total'] or 0
        lost = Distraction.objects.filter(owner=request.user, created_at__date=day).aggregate(total=Sum('minutes'))['total'] or 0
        chart.append({'label': day.strftime('%a'), 'minutes': minutes, 'distraction': lost, 'date': day})
    best_day = max([item['minutes'] for item in chart] + [0])
    chart_max = max(best_day, 1)
    return render(request, 'progress.html', {'subject_stats': subject_stats, 'total_minutes': StudySession.objects.filter(owner=request.user).aggregate(total=Sum('minutes'))['total'] or 0, 'distraction_minutes': Distraction.objects.filter(owner=request.user).aggregate(total=Sum('minutes'))['total'] or 0, 'completed_count': Task.objects.filter(owner=request.user, completed=True).count(), 'task_count': Task.objects.filter(owner=request.user).count(), 'chart': chart, 'chart_max': chart_max, 'best_day': best_day, 'today': localdate()})


@login_required
def progress_report_pdf(request):
    user = request.user
    subjects = Subject.objects.filter(owner=user)
    completed_count = Task.objects.filter(owner=user, completed=True).count()
    task_count = Task.objects.filter(owner=user).count()
    total_minutes = StudySession.objects.filter(owner=user).aggregate(total=Sum('minutes'))['total'] or 0
    distraction_minutes = Distraction.objects.filter(owner=user).aggregate(total=Sum('minutes'))['total'] or 0
    subject_rows = [['Subject', 'Focus minutes', 'Completed tasks', 'Total tasks']]
    for subject in subjects:
        subject_rows.append([
            subject.name,
            StudySession.objects.filter(owner=user, subject=subject).aggregate(total=Sum('minutes'))['total'] or 0,
            Task.objects.filter(owner=user, subject=subject, completed=True).count(),
            Task.objects.filter(owner=user, subject=subject).count(),
        ])

    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=0.6 * inch, leftMargin=0.6 * inch)
    styles = getSampleStyleSheet()
    story = [
        Paragraph('StudyFlow Progress Report', styles['Title']),
        Paragraph(f'Learner: {user.username} · Generated: {localdate():%B %d, %Y}', styles['Normal']),
        Spacer(1, 18),
        Paragraph(f'Tasks completed: {completed_count} of {task_count}', styles['Heading2']),
        Paragraph(f'Total focus time: {total_minutes} minutes', styles['Normal']),
        Paragraph(f'Distraction time: {distraction_minutes} minutes', styles['Normal']),
        Spacer(1, 18),
        Paragraph('Performance by subject', styles['Heading2']),
    ]
    table = Table(subject_rows, repeatRows=1, colWidths=[2.2 * inch, 1.4 * inch, 1.3 * inch, 1.1 * inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#17213c')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d9deea')),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fc')),
        ('PADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(table)
    document.build(story)
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="studyflow-progress-report.pdf"'
    return response

def _reminder_datetime(value):
    parsed = parse_datetime(value or '')
    if not parsed:
        return timezone.now() + timedelta(hours=1)
    return timezone.make_aware(parsed) if timezone.is_naive(parsed) else parsed

@login_required
def notifications_page(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'read':
            Reminder.objects.filter(owner=request.user, id=request.POST.get('reminder')).update(read=True)
        elif action == 'read_all':
            Reminder.objects.filter(owner=request.user, read=False).update(read=True)
        elif action == 'delete':
            Reminder.objects.filter(owner=request.user, id=request.POST.get('reminder')).delete()
        elif action == 'clear_all':
            Reminder.objects.filter(owner=request.user).delete()
        else:
            Reminder.objects.create(owner=request.user, title=request.POST.get('title', 'Study reminder'), remind_at=_reminder_datetime(request.POST.get('remind_at')), recurring=request.POST.get('recurring') == 'on')
        return redirect('notifications')
    return render(request, 'notifications.html', {'reminders': Reminder.objects.filter(owner=request.user), 'unread_count': Reminder.objects.filter(owner=request.user, read=False).count()})

@login_required
def planner_page(request):
    _seed_user(request.user)
    if request.method == 'POST':
        StudyPlan.objects.create(owner=request.user, subject_id=request.POST.get('subject') or None, title=request.POST.get('title', 'Study block'), day_of_week=request.POST.get('day_of_week', 0), start_time=request.POST.get('start_time') or '18:00', duration_minutes=request.POST.get('duration_minutes') or 25)
        return redirect('planner')
    plans = StudyPlan.objects.filter(owner=request.user, active=True).select_related('subject').order_by('day_of_week', 'start_time')
    return render(request, 'planner.html', {'plans': plans, 'subjects': Subject.objects.filter(owner=request.user), 'days': StudyPlan.DAYS})

@login_required
def profile_page(request):
    if request.method == 'POST':
        request.user.first_name = request.POST.get('first_name', '').strip()
        request.user.last_name = request.POST.get('last_name', '').strip()
        request.user.email = request.POST.get('email', '').strip()
        request.user.save(update_fields=['first_name', 'last_name', 'email'])
        return redirect('profile')
    return render(request, 'profile.html')

@login_required
@ratelimit(key='user', rate='20/m', method='POST', block=True)
def assistant_page(request):
    answer = ''
    action = 'ask'
    question = ''
    if request.method == 'POST':
        action = request.POST.get('action', 'ask')
        question = request.POST.get('question', '').strip()
        context = {
            'subjects': ', '.join(Subject.objects.filter(owner=request.user).values_list('name', flat=True)),
            'total_tasks': Task.objects.filter(owner=request.user).count(),
            'completed_tasks': Task.objects.filter(owner=request.user, completed=True).count(),
            'total_minutes': StudySession.objects.filter(owner=request.user).aggregate(total=Sum('minutes'))['total'] or 0,
            'distraction_minutes': Distraction.objects.filter(owner=request.user).aggregate(total=Sum('minutes'))['total'] or 0,
        }
        answer = generate_answer(action, question or 'Help me study more effectively.', context)
    return render(request, 'assistant.html', {'answer': answer, 'action': action, 'question': question, 'ai_enabled': bool(settings.AI_API_KEY)})

@ratelimit(key='ip', rate='10/m', method='POST', block=True)
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect('dashboard')
    return render(request, 'auth.html', {'form': form, 'mode': 'login'})


@ratelimit(key='ip', rate='5/m', method='POST')
def signup_view(request):
    form = SignupForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        email = form.cleaned_data.get('email', '')

        verification_required = settings.REQUIRE_EMAIL_VERIFICATION

        if verification_required and not settings.EMAIL_DELIVERY_CONFIGURED:
            form.add_error(
                None,
                'Email verification is required, but email delivery is not configured. Please contact the administrator.'
            )
            return render(request, 'auth.html', {
                'form': form,
                'mode': 'signup'
            })

        if verification_required and not email:
            form.add_error(
                'email',
                'Email is required when email verification is enabled.'
            )
            return render(request, 'auth.html', {
                'form': form,
                'mode': 'signup'
            })

        user = get_user_model().objects.create_user(
            username=form.cleaned_data['username'],
            email=email,
            password=form.cleaned_data['password1'],
            is_active=not verification_required
        )

        user.role = 'student'
        user.save(update_fields=['role'])

        if not verification_required:
            login(request, user)
            _seed_user(user)
            return redirect('dashboard')

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        verify_url = request.build_absolute_uri(
            reverse('verify_email', kwargs={
                'uidb64': uid,
                'token': token
            })
        )

        try:
            send_mail(
                'Verify your StudyFlow account',
                f'Welcome to StudyFlow. Verify your account here: {verify_url}',
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False
            )

        except Exception:
            logger.exception("StudyFlow verification email failed")
            user.delete()

            form.add_error(
                None,
                'We could not send the verification email. Please try again later.'
            )

            return render(request, 'auth.html', {
                'form': form,
                'mode': 'signup'
            })

        return render(request, 'auth.html', {
            'form': form,
            'mode': 'verify_sent',
            'email': user.email
        })

    return render(request, 'auth.html', {
        'form': form,
        'mode': 'signup'
    })

def verify_email(request, uidb64, token):
    try:
        user = get_user_model().objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (TypeError, ValueError, OverflowError, get_user_model().DoesNotExist):
        raise Http404('Invalid verification link')
    if not default_token_generator.check_token(user, token):
        return render(request, 'auth.html', {'mode': 'invalid_link'})
    user.is_active = True
    user.save(update_fields=['is_active'])
    login(request, user)
    return redirect('dashboard')

def _verification_url(request, user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return request.build_absolute_uri(reverse('verify_email', kwargs={'uidb64': uid, 'token': token}))

@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def resend_verification(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        user = get_user_model().objects.filter(email__iexact=email, is_active=False).first()
        if user and settings.EMAIL_DELIVERY_CONFIGURED:
            try:
                send_mail('Verify your StudyFlow account', f'Welcome to StudyFlow. Verify your account here: {_verification_url(request, user)}', settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
            except Exception:
                pass
        return render(request, 'resend_verification.html', {'sent': True, 'email': email})
    return render(request, 'resend_verification.html')

@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def password_reset_request(request):
    if request.method == 'POST':
        email = request.POST.get('email', '')
        for user in get_user_model().objects.filter(email__iexact=email, is_active=True):
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = request.build_absolute_uri(reverse('password_reset_confirm', kwargs={'uidb64': uid, 'token': token}))
            try:
                send_mail('Reset your StudyFlow password', f'Reset your password here: {reset_url}', settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)
            except Exception:
                pass
        return redirect('password_reset_done')
    return render(request, 'password_reset_form.html')

def password_reset_done(request):
    return render(request, 'password_reset_done.html')

def password_reset_confirm(request, uidb64, token):
    try:
        user = get_user_model().objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (TypeError, ValueError, OverflowError, get_user_model().DoesNotExist):
        raise Http404('Invalid password reset link')
    if not default_token_generator.check_token(user, token):
        return render(request, 'auth.html', {'mode': 'invalid_link'})
    if request.method == 'POST':
        password = request.POST.get('password1', '')
        if password and password == request.POST.get('password2', ''):
            user.set_password(password)
            user.save(update_fields=['password'])
            return redirect('password_reset_complete')
    return render(request, 'password_reset_confirm.html')

def password_reset_complete(request):
    return render(request, 'password_reset_complete.html')

def logout_view(request):
    logout(request)
    return redirect('landing')
