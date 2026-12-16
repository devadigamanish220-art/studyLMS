# StudyFlow

StudyFlow is a focused learning workspace inspired by the supplied project flowcharts: plan subjects, manage tasks, run focus sessions, and track progress in one calm dashboard.

The `/health/` endpoint reports the active database engine, migration state, and whether storage is persistent. Production is fully durable only when it reports `database_engine: postgresql` and `persistent_storage: true`.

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

### Configure real email verification on Render

1. Enable 2-Step Verification on the Gmail account that will send StudyFlow mail.
2. Open Google Account **Security → 2-Step Verification → App passwords**.
3. Create an app password named `StudyFlow Render` and copy the generated 16-character value. This is not your normal Gmail password.
4. In Render, open the StudyFlow service → **Environment** and set:

   - `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`
   - `EMAIL_HOST=smtp.gmail.com`
   - `EMAIL_PORT=587`
   - `EMAIL_USE_TLS=1`
   - `EMAIL_HOST_USER=your-sending-account@gmail.com`
   - `EMAIL_HOST_PASSWORD=the-generated-app-password`
   - `DEFAULT_FROM_EMAIL=StudyFlow <your-sending-account@gmail.com>`
   - `REQUIRE_EMAIL_VERIFICATION=1`

5. Save the environment variables and redeploy. New accounts remain inactive until the link in the email is opened.

### Enable the AI Study Assistant

The assistant works with a local fallback without an API key. To enable AI-generated answers on Render, add `AI_API_KEY` in the service environment. The blueprint also provides `AI_MODEL` (default `gpt-4o-mini`) and `AI_BASE_URL` (default `https://api.openai.com/v1`). Keep the API key server-side; never place it in templates or browser JavaScript.

The application will show a clear configuration error instead of creating an unusable account if SMTP is enabled without all required credentials. Local development keeps verification disabled by default and uses Django's console email backend.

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
