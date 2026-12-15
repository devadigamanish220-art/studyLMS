from datetime import date
from django.test import TestCase
from django.urls import reverse
from accounts.models import User
from students.models import Subject
from activities.models import Task
from .models import GuidanceNote

class ManagementPortalTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(username='student', password='StrongPass123!', role='student')
        self.faculty = User.objects.create_user(username='faculty', password='StrongPass123!', role='faculty')
        self.subject = Subject.objects.create(owner=self.student, name='Algorithms')

    def test_student_cannot_enter_management_portal(self):
        self.client.login(username='student', password='StrongPass123!')
        response = self.client.get(reverse('management_dashboard'))
        self.assertRedirects(response, reverse('dashboard'))

    def test_faculty_can_assign_task_and_add_note(self):
        self.client.login(username='faculty', password='StrongPass123!')
        response = self.client.post(reverse('management_dashboard'), {'action': 'assign_task', 'student': self.student.id, 'subject': self.subject.id, 'title': 'Review sorting', 'due_date': date.today(), 'minutes': 30})
        self.assertRedirects(response, reverse('management_dashboard'))
        self.assertTrue(Task.objects.filter(owner=self.student, assigned_by=self.faculty, title='Review sorting').exists())
        response = self.client.post(reverse('management_dashboard'), {'action': 'add_note', 'student': self.student.id, 'subject': self.subject.id, 'body': 'Try explaining the invariant aloud.'})
        self.assertRedirects(response, reverse('management_dashboard'))
        self.assertTrue(GuidanceNote.objects.filter(author=self.faculty, student=self.student).exists())
