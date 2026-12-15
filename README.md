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

For optional Gmail delivery, use `smtp.gmail.com`, port `587`, TLS enabled, your Gmail address as
`EMAIL_HOST_USER`, and a Google App Password as `EMAIL_HOST_PASSWORD`. Do not
use your normal Gmail password. For other providers, use their SMTP hostname,
port, TLS setting, and an approved sender address.

The local default remains Django's console email backend, so local verification
links are printed in the development server terminal. Render uses SMTP after
the blueprint environment variables are filled in. Email is not required for
the core product: `REQUIRE_EMAIL_VERIFICATION=0` lets users create an account,
log in, and use the workspace without email. Set it to `1` only after SMTP is
configured if mandatory verification is desired.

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

## Available modules

- **Accounts & security:** signup, login/logout, email verification, password reset,
  rate-limited auth endpoints, role-aware users, secure production cookies, and
  health monitoring.
- **Student workspace:** dashboard, subjects, tasks, priorities, due dates,
  completion state, per-user data isolation, and responsive navigation.
- **Study activity:** focus sessions, session notes, study-time tracking,
  recurring weekly study plans, and reminders/notifications.
- **Progress analytics:** weekly goals, completion metrics, study rhythm data,
  progress summaries, and a dynamic seven-day chart.
- **Faculty/admin portal:** student roster, task assignment, guidance notes,
  management dashboard, and role protection.
- **API:** task toggle, task creation, and study-session creation endpoints under
  `/api/`.
- **Operations:** Django admin, migrations, WhiteNoise static files, Render
  Blueprint deployment, CI checks, production logging, and `/health/`.

## Build roadmap

1. Student workspace foundation and dashboard (complete)
2. Core learning workspace pages and CRUD flows (complete)
3. Faculty/admin portal: student rosters, task assignment, guidance notes, and reports (complete)
4. Notifications, recurring reminders, richer charts, and persistent PostgreSQL deployment (notifications/planner/charts complete; PostgreSQL remains)
5. Production hardening: email verification, password reset, secure cookies, HSTS, environment-based PostgreSQL/email settings, rate limiting, health monitoring, and automated CI checks (complete)
