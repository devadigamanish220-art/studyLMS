from django.urls import path
from . import views

urlpatterns = [
    path('tasks/<int:task_id>/toggle/', views.toggle_task, name='toggle_task'),
    path('tasks/create/', views.create_task, name='create_task'),
    path('sessions/create/', views.create_session, name='create_session'),
    path('distractions/create/', views.create_distraction, name='create_distraction'),
]
