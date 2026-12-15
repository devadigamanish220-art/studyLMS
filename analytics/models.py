from django.conf import settings
from django.db import models

class Goal(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='goals')
    title = models.CharField(max_length=180)
    progress = models.PositiveIntegerField(default=0)
    target = models.PositiveIntegerField(default=100)
    deadline = models.DateField(null=True, blank=True)
