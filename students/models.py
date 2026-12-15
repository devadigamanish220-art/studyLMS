from django.conf import settings
from django.db import models

class Subject(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=120)
    color = models.CharField(max_length=20, default='#ffb84d')
    target_hours = models.PositiveIntegerField(default=20)

    def __str__(self):
        return self.name
