# LaunchPad — Student Placement Assistant

**A web-based placement companion that helps students organise applications, develop career skills, practise interviews and manage resumes in one place.**

- **Live app:** https://launchpad-1-6359.onrender.com
- **Source code:** https://github.com/faviaannn/LaunchPad

LaunchPad is a student portfolio project built with Python and Flask. It combines practical placement workflows in one dashboard, with account-based access and persistent database storage in production.

## Features

| Module | Capabilities |
| --- | --- |
| Accounts | Student registration, login and personal workspace. |
| Dashboard | Application totals, interview progress, skills and recent activity. |
| Applications | Add, search, edit and delete applications; track Applied, Interview, Selected and Rejected statuses. |
| Skills | Record skills and proficiency levels. |
| Interview practice | Practise category-based questions and receive structured, rule-based feedback. |
| Interview history | Save scores and review previous attempts and average performance. |
| Resume builder | Enter personal, education, project and experience details to generate a PDF resume. |
| Resume uploads | Upload and download PDF/DOCX files; file bytes are stored in the database. |
| Analytics and export | Review placement progress and export application records as CSV. |

**Important:** Interview feedback is produced by programmed checks and keyword/structure signals. It is not an AI interviewer and does not verify factual correctness.

## Screenshots

Genuine screenshots should be captured from the running app using fictional demo data. See the [screenshot checklist](docs/screenshots.md). Do not publish passwords, personal documents, real email addresses or secret values.

Suggested captures: dashboard, application tracker, skills, interview practice/history, resume builder and generated PDF, analytics.

## Technology

| Layer | Technology |
| --- | --- |
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript, Jinja |
| Local database | SQLite |
| Production database | PostgreSQL on Neon |
| Driver | psycopg |
| PDF generation | ReportLab |
| Production server | Gunicorn |
| Hosting | Render |
| Version control / CI | Git, GitHub, GitHub Actions, pytest |

See [Technical Architecture](docs/architecture.md) for components, data flows and design decisions.

## Run locally

### 1. Clone

```bash
git clone https://github.com/faviaannn/LaunchPad.git
cd LaunchPad
```

### 2. Create and activate a virtual environment

**Windows PowerShell**
```powershell
python -m venv venv
.\\venv\\Scripts\\Activate.ps1
```

**macOS / Linux**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Set a local secret key

**Windows PowerShell**
```powershell
$env:SECRET_KEY = "replace-with-a-long-random-local-development-secret"
```

**macOS / Linux**
```bash
export SECRET_KEY="replace-with-a-long-random-local-development-secret"
```

Local development uses SQLite when `DATABASE_URL` is not set. Never use production secrets in local examples or commit real secrets.

### 5. Run

```bash
python app.py
```

Open http://127.0.0.1:5000.

## Production deployment

The live application runs on Render with PostgreSQL hosted by Neon. The production start command is:

```bash
gunicorn app:app
```

Configure `DATABASE_URL` and `SECRET_KEY` in the hosting provider's environment settings. Never put credentials in source code, documentation or screenshots.

## Automated checks

GitHub Actions runs on pushes and pull requests targeting `main`. It installs test dependencies, runs `pytest`, and checks Python syntax with `python -m compileall -q app.py`. See [the workflow](.github/workflows/launchpad-checks.yml).

## Project structure

```text
LaunchPad/
├── app.py
├── requirements.txt
├── tests/
│   ├── test_security.py
│   └── test_resume_storage.py
├── .github/workflows/launchpad-checks.yml
├── static/
│   ├── css/
│   └── js/
├── templates/
├── docs/
│   ├── architecture.md
│   ├── presentation-guide.md
│   └── screenshots.md
└── README.md
```

## Security and data handling

- Passwords are stored as Werkzeug password hashes, not plain text.
- Authenticated routes use a login-required decorator.
- POST requests require a session-bound CSRF token.
- Production requires a private `SECRET_KEY`; session cookies use HttpOnly and SameSite settings, with Secure enabled in production.
- Resume uploads accept PDF and DOCX extensions and are limited to 5 MB.
- Uploaded resume bytes are stored in PostgreSQL `BYTEA` / SQLite `BLOB`, so they do not depend on Render's temporary filesystem.
- Database credentials and secret keys must remain outside the repository.

## Portfolio demo

Use the [presentation and demo guide](docs/presentation-guide.md) for a five-minute walkthrough, technical explanations and common review questions.

## Future improvements

- Browser-based end-to-end tests and PostgreSQL integration tests in CI.
- Accessibility and keyboard-navigation review.
- Optional object storage if resume volume grows.
- More advanced interview practice with transparent scoring explanations.

---

Built as a student portfolio project.
