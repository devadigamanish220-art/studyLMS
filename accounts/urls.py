from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('signup/', views.signup_view, name='signup'),
    path('verify/<uidb64>/<token>/', views.verify_email, name='verify_email'),
    path('verify/resend/', views.resend_verification, name='resend_verification'),
    path('password-reset/', views.password_reset_request, name='password_reset'),
    path('password-reset/done/', views.password_reset_done, name='password_reset_done'),
    path('password-reset/<uidb64>/<token>/', views.password_reset_confirm, name='password_reset_confirm'),
    path('password-reset/complete/', views.password_reset_complete, name='password_reset_complete'),
    path('tasks/', views.tasks_page, name='tasks'),
    path('subjects/', views.subjects_page, name='subjects'),
    path('sessions/', views.sessions_page, name='sessions'),
    path('progress/', views.progress_page, name='progress'),
    path('analytics/', views.progress_page, name='analytics'),
    path('analytics/report.pdf', views.progress_report_pdf, name='progress_report_pdf'),
    path('notifications/', views.notifications_page, name='notifications'),
    path('planner/', views.planner_page, name='planner'),
    path('profile/', views.profile_page, name='profile'),
    path('assistant/', views.assistant_page, name='assistant'),
]
