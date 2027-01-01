# LaunchPad — Technical Architecture

## System overview

LaunchPad uses a small Flask application architecture. The browser provides the interface, Flask handles routes and business logic, and a relational database stores account and placement data.

```mermaid
flowchart TD
    U[Student browser] -->|HTTP| F[Flask application]
    F --> AUTH[Authentication and session checks]
    F --> CSRF[CSRF validation on POST]
    F --> ROUTES[Application routes and business logic]
    ROUTES --> T[Jinja templates and static assets]
    ROUTES --> DB[(Database)]
    DB --> SQLITE[SQLite for local development]
    DB --> PG[(PostgreSQL on Neon in production)]
    ROUTES --> PDF[ReportLab PDF generation]
    ROUTES --> CSV[CSV export]
    RENDER[Render hosting] --> F
    CI[GitHub Actions] -->|pytest and syntax checks| REPO[GitHub repository]
```

## Main components

### Frontend
- HTML templates rendered with Jinja.
- CSS for shared styling.
- JavaScript for client-side interactions such as application filtering and interview question selection/evaluation.
- Dashboard and resume builder page views.

### Flask backend
- `app.py` defines account, dashboard, application, skills, interview, export and resume routes.
- `login_required` protects routes requiring an authenticated session.
- The database helper selects PostgreSQL when `DATABASE_URL` is configured; otherwise it uses SQLite.
- A PostgreSQL connection wrapper adapts parameter placeholders for psycopg.

### Database tables
- `users`: account identity and password hash.
- `applications`: company, role, status, applied date and account association.
- `skills`: skill name, proficiency level and account association.
- `interview_scores`: saved practice scores and timestamps.
- `student_profiles`: profile and career-goal information per account.
- `uploaded_resumes`: filename, timestamp and binary file data per account.

Local development uses SQLite. Production uses PostgreSQL. Resume bytes are stored as SQLite BLOB or PostgreSQL BYTEA, avoiding dependence on an ephemeral application filesystem.

## Typical request flows

### Authentication
1. A student submits the login form.
2. Flask retrieves the account and checks the password against its stored Werkzeug hash.
3. On success, the session is populated and the student is redirected to the dashboard.

### Application tracking
1. The student submits company, role, status and date.
2. Flask validates the values and requires a valid CSRF token.
3. The record is stored with the authenticated account association.
4. The dashboard refreshes its totals and recent activity.

### Interview practice
1. JavaScript selects a question from the chosen category.
2. The student writes an answer.
3. Programmed checks assess signals such as answer length, relevant terms and structure.
4. The score is submitted to Flask and saved in `interview_scores`.
5. Saved records feed the dashboard's history and summary.

The evaluator is a rules-based practice aid. It is not a language model and does not determine factual correctness.

### Resume upload/download
1. An authenticated student submits a PDF or DOCX.
2. Flask checks the filename extension, empty-file condition and request size limit (5 MB).
3. File bytes and metadata are stored in the database for that account.
4. The download route retrieves the bytes for the authenticated account.

### PDF generation
The resume form is submitted to Flask, which validates required details, builds a PDF with ReportLab and returns it as a download.

## Security design
- Passwords are hashed with Werkzeug helpers.
- Authenticated routes use a login-required decorator.
- POST requests require a session-bound CSRF token checked with a constant-time comparison.
- Production startup fails if `SECRET_KEY` is missing.
- Session cookies use HttpOnly and SameSite settings; Secure is enabled in production.
- Resume uploads are limited to PDF/DOCX extensions and 5 MB.
- User data queries should remain scoped to the authenticated account.

## Deployment and delivery
- Source control: GitHub, deployment branch `main`.
- CI: GitHub Actions runs pytest and a Python syntax check.
- Hosting: Render, running Gunicorn.
- Production database: Neon PostgreSQL, configured through `DATABASE_URL`.
- Secrets are configured in the hosting environment, not committed to Git.

## Trade-offs and future work
- SQLite keeps local setup simple; PostgreSQL provides a managed production database.
- Database-backed resume storage survives application redeployments. External object storage may be preferable if file volume grows substantially.
- The interview evaluator is intentionally lightweight and transparent. Future scoring improvements should explain their criteria and avoid presenting automated feedback as a definitive judgement.
- Browser end-to-end tests and PostgreSQL-backed CI tests would strengthen release confidence.
