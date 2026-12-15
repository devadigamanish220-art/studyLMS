from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from .models import User
from students.models import Subject
from activities.models import Task

class WorkspaceFlowTests(TestCase):
    def test_homepage_is_public_and_links_to_auth(self):
        response = self.client.get(reverse('landing'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Start learning for free')
        self.assertContains(response, reverse('login'))

    def test_signup_creates_workspace_and_seeds_data(self):
        response = self.client.post(reverse('signup'), {'username': 'learner', 'email': 'learner@example.com', 'password1': 'StrongPass123!', 'password2': 'StrongPass123!'})
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(username='learner')
        self.assertFalse(user.is_active)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        response = self.client.get(reverse('verify_email', kwargs={'uidb64': uid, 'token': token}))
        self.assertRedirects(response, reverse('dashboard'))
        user.refresh_from_db()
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
