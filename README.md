# StudyFlow

StudyFlow is a focused learning workspace inspired by the supplied project flowcharts: plan subjects, manage tasks, run focus sessions, and track progress in one calm dashboard.

## Run locally

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/signup/` and create an account. The first account receives demo subjects, tasks, and a weekly goal.

## Free deployment

The repository includes `render.yaml`, `Procfile`, and `build.sh` for a free Render web service. Connect the repository in Render and deploy from the blueprint. For persistent production data, create a free PostgreSQL database with Neon or Supabase and set `DATABASE_URL` in the web service.

Production environment variables:

- `SECRET_KEY`: a random long secret
- `DEBUG=0`
- `ALLOWED_HOSTS=your-service.onrender.com`
- `CSRF_TRUSTED_ORIGINS=https://your-service.onrender.com`
- `DATABASE_URL`: PostgreSQL connection string
- `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`
- `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`

## Product scope

- Authenticated student workspace
- Subjects, tasks, priorities, due dates, and completion state
- Focus timer UI and study session model
- Weekly goal and study-rhythm analytics surface
- Dedicated Tasks, Subjects, Study Sessions, and Progress pages
- Live task creation and completion flow with per-user data isolation
- Responsive desktop/mobile theme
- API endpoints for task toggle, task creation, and study sessions
- Django admin-ready data models for faculty/admin expansion

## Build roadmap

1. Student workspace foundation and dashboard (complete)
2. Core learning workspace pages and CRUD flows (complete)
3. Faculty/admin portal: student rosters, task assignment, guidance notes, and reports (complete)
4. Notifications, recurring reminders, richer charts, and persistent PostgreSQL deployment (notifications/planner/charts complete; PostgreSQL remains)
5. Production hardening: email verification, password reset, secure cookies, HSTS, environment-based PostgreSQL/email settings, rate limiting, health monitoring, and automated CI checks (complete)
