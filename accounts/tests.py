import re
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from .models import User
from students.models import Subject
from activities.models import Task

class WorkspaceFlowTests(TestCase):
    def test_homepage_is_public_and_links_to_auth(self):
        response = self.client.get(reverse('landing'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Start learning for free')
        self.assertContains(response, reverse('login'))

    def test_health_reports_database_engine_and_migration_state(self):
        response = self.client.get(reverse('health'))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['database'], 'ok')
        self.assertIn(payload['database_engine'], {'sqlite', 'postgresql'})
        self.assertEqual(payload['migrations'], 'ok')

    def test_dashboard_sidebar_uses_real_feature_routes(self):
        user = User.objects.create_user(username='navuser', password='StrongPass123!')
        self.client.force_login(user)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, f'href="{reverse("tasks")}"')
        self.assertContains(response, f'href="{reverse("sessions")}"')
        self.assertContains(response, f'href="{reverse("planner")}"')
        self.assertContains(response, f'href="{reverse("progress")}"')
        self.assertContains(response, f'href="{reverse("notifications")}"')
        self.assertContains(response, f'href="{reverse("subjects")}"')

    def test_signup_creates_workspace_and_seeds_data(self):
        response = self.client.post(reverse('signup'), {'username': 'learner', 'email': '', 'password1': 'StrongPass123!', 'password2': 'StrongPass123!'})
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(username='learner')
        self.assertTrue(user.is_active)
        self.assertEqual(Subject.objects.filter(owner=user).count(), 3)
        self.assertEqual(Task.objects.filter(owner=user).count(), 3)

    def test_protected_pages_require_login(self):
        for name in ['dashboard', 'tasks', 'subjects', 'sessions', 'progress', 'notifications', 'planner']:
            response = self.client.get(reverse(name))
            self.assertRedirects(response, f'{reverse("login")}?next={reverse(name)}')

    def test_password_reset_page_is_available(self):
        response = self.client.get(reverse('password_reset'))
        self.assertEqual(response.status_code, 200)

    def test_progress_report_pdf_downloads(self):
        user = User.objects.create_user(username='reportuser', password='StrongPass123!')
        self.client.force_login(user)
        response = self.client.get(reverse('progress_report_pdf'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF'))

    @override_settings(REQUIRE_EMAIL_VERIFICATION=True, EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', EMAIL_DELIVERY_CONFIGURED=True)
    def test_email_verification_sends_link_and_activates_account(self):
        response = self.client.post(reverse('signup'), {'username': 'verified', 'email': 'verified@example.com', 'password1': 'StrongPass123!', 'password2': 'StrongPass123!'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Verify your email')
        self.assertFalse(User.objects.get(username='verified').is_active)
        self.assertEqual(len(mail.outbox), 1)
        verify_url = re.search(r'http://testserver/verify/[^\s]+', mail.outbox[0].body).group(0)
        response = self.client.get(verify_url)
        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(User.objects.get(username='verified').is_active)

    @override_settings(REQUIRE_EMAIL_VERIFICATION=True, EMAIL_BACKEND='django.core.mail.backends.console.EmailBackend', EMAIL_DELIVERY_CONFIGURED=False)
    def test_signup_is_blocked_when_email_delivery_is_not_configured(self):
        response = self.client.post(reverse('signup'), {'username': 'fallback', 'email': 'fallback@example.com', 'password1': 'StrongPass123!', 'password2': 'StrongPass123!'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'email delivery is not configured')
        self.assertFalse(User.objects.filter(username='fallback').exists())

    @override_settings(
        REQUIRE_EMAIL_VERIFICATION=True,
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        EMAIL_HOST='smtp.gmail.com',
        EMAIL_PORT=587,
        EMAIL_HOST_USER='sender@gmail.com',
        EMAIL_HOST_PASSWORD='gmail-app-password',
        EMAIL_USE_TLS=True,
        EMAIL_DELIVERY_CONFIGURED=True,
    )
    def test_gmail_smtp_configuration_requires_email_verification(self):
        response = self.client.post(reverse('signup'), {
            'username': 'gmailuser',
            'email': 'gmailuser@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Verify your email')
        self.assertFalse(User.objects.get(username='gmailuser').is_active)

    def test_profile_can_be_updated(self):
        user = User.objects.create_user(username='profileuser', password='StrongPass123!')
        self.client.force_login(user)
        response = self.client.post(reverse('profile'), {'first_name': 'Study', 'last_name': 'Flow', 'email': 'profile@example.com'})
        self.assertRedirects(response, reverse('profile'))
        user.refresh_from_db()
        self.assertEqual(user.get_full_name(), 'Study Flow')
        self.assertEqual(user.email, 'profile@example.com')

    def test_tasks_page_accepts_general_study_without_subject_id(self):
        user = User.objects.create_user(username='generalstudy', password='StrongPass123!')
        self.client.force_login(user)
        response = self.client.post(reverse('tasks'), {
            'title': 'General study task',
            'subject': '',
            'notes': 'No category selected.',
            'due_date': '',
            'priority': 'medium',
            'minutes': 30,
        })
        self.assertRedirects(response, reverse('tasks'))
        task = Task.objects.get(owner=user, title='General study task')
        self.assertIsNone(task.subject)
        self.assertEqual(task.notes, 'No category selected.')

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', EMAIL_DELIVERY_CONFIGURED=True)
    def test_resend_verification_sends_for_inactive_account(self):
        User.objects.create_user(username='inactive', email='inactive@example.com', password='StrongPass123!', is_active=False)
        response = self.client.post(reverse('resend_verification'), {'email': 'inactive@example.com'})
        self.assertContains(response, 'Request received')
        self.assertEqual(len(mail.outbox), 1)

    def test_ai_assistant_uses_local_fallback_without_api_key(self):
        user = User.objects.create_user(username='coachuser', password='StrongPass123!')
        self.client.force_login(user)
        response = self.client.post(reverse('assistant'), {'action': 'improve', 'question': 'How can I improve?'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Start with one focused 25-minute session')
