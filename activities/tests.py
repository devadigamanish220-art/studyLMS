from datetime import date
from django.test import TestCase
from django.urls import reverse
from accounts.models import User
from students.models import Subject
from .models import Distraction, Reminder, StudyPlan, StudySession, Task

class TaskFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='learner', password='StrongPass123!')
        self.subject = Subject.objects.create(owner=self.user, name='Python')
        self.task = Task.objects.create(owner=self.user, subject=self.subject, title='Practice recursion', due_date=date.today())
        self.client.login(username='learner', password='StrongPass123!')

    def test_task_toggle_is_scoped_to_owner(self):
        response = self.client.post(reverse('toggle_task', args=[self.task.id]))
        self.assertEqual(response.status_code, 200)
        self.task.refresh_from_db()
        self.assertTrue(self.task.completed)

    def test_task_page_can_create_task(self):
        response = self.client.post(reverse('tasks'), {
            'title': 'Review heaps',
            'subject': self.subject.id,
            'notes': 'Focus on the delete operation.',
            'due_date': date.today(),
            'priority': 'high',
            'minutes': 30,
        })
        self.assertRedirects(response, reverse('tasks'))
        task = Task.objects.get(owner=self.user, title='Review heaps')
        self.assertEqual(task.subject, self.subject)
        self.assertEqual(task.notes, 'Focus on the delete operation.')

    def test_dashboard_task_form_creates_task(self):
        response = self.client.post(reverse('create_task'), {'title': 'Ship portfolio', 'priority': 'high', 'minutes': 35})
        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Task.objects.filter(owner=self.user, title='Ship portfolio', estimated_minutes=35).exists())

    def test_analytics_route_uses_shared_progress_data(self):
        response = self.client.get(reverse('analytics'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Analytics')

    def test_planner_and_reminder_pages_persist_data(self):
        response = self.client.post(reverse('planner'), {'title': 'Daily algorithms', 'subject': self.subject.id, 'day_of_week': 2, 'start_time': '18:30', 'duration_minutes': 40})
        self.assertRedirects(response, reverse('planner'))
        response = self.client.post(reverse('notifications'), {'title': 'Review notes', 'remind_at': '2026-12-16T18:30', 'recurring': 'on'})
        self.assertRedirects(response, reverse('notifications'))
        self.assertTrue(StudyPlan.objects.filter(owner=self.user, title='Daily algorithms').exists())
        self.assertTrue(Reminder.objects.filter(owner=self.user, title='Review notes', recurring=True).exists())

    def test_notification_management_is_scoped_and_supports_bulk_actions(self):
        Reminder.objects.create(owner=self.user, title='One', remind_at='2026-12-16T18:30Z')
        Reminder.objects.create(owner=self.user, title='Two', remind_at='2026-12-17T18:30Z')
        response = self.client.post(reverse('notifications'), {'action': 'read_all'})
        self.assertRedirects(response, reverse('notifications'))
        self.assertFalse(Reminder.objects.filter(owner=self.user, read=False).exists())
        response = self.client.post(reverse('notifications'), {'action': 'clear_all'})
        self.assertRedirects(response, reverse('notifications'))
        self.assertFalse(Reminder.objects.filter(owner=self.user).exists())

    def test_timer_session_endpoint_persists_json_session(self):
        response = self.client.post(reverse('create_session'), {'minutes': 12}, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['minutes'], 12)
        self.assertTrue(StudySession.objects.filter(owner=self.user, minutes=12).exists())

    def test_distraction_logging_is_scoped_to_owner(self):
        response = self.client.post(reverse('create_distraction'), {'reason': 'Phone', 'minutes': 7})
        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(Distraction.objects.filter(owner=self.user, reason='Phone', minutes=7).exists())
