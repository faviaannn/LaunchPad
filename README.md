# LaunchPad — Placement Assistant

LaunchPad is a web-based placement companion built to help students organise their job search and prepare for career opportunities in one place.

It brings application tracking, skill management, interview practice, resume tools and placement progress analytics into a single dashboard.

## Features

- **Account access:** Student registration and login.
- **Placement dashboard:** Overview of application progress and recent activity.
- **Application tracker:** Add, search, edit and delete job applications.
- **Skills tracker:** Record skills and proficiency levels.
- **Interview preparation:** Practise interview questions and review scoring history.
- **Resume builder:** Create and download a formatted PDF resume.
- **Resume uploads:** Upload and manage an existing resume.
- **Placement analytics:** Review application status and progress statistics.
- **CSV export:** Download application records.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite for local development; PostgreSQL for deployment |
| Database driver | psycopg |
| PDF generation | ReportLab |
| Production server | Gunicorn |
| Hosting / database | Render / Neon |
| Version control | Git, GitHub |

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/faviaannn/LaunchPad.git
cd LaunchPad
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the development server

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## Deployment notes

The production deployment uses Render with a PostgreSQL database hosted by Neon.

Configure these environment variables in the hosting dashboard:

- `DATABASE_URL`: PostgreSQL connection string supplied by Neon.
- `SECRET_KEY`: A strong, randomly generated secret. Keep it private and never commit it to Git.
- `PYTHON_VERSION`: The Python version selected for the deployment, if required by the host.

The production start command is:

```bash
gunicorn app:app
```

Never commit passwords, database connection strings, secret keys, virtual environments or local database files.

## Project structure

```text
LaunchPad/
├── app.py
├── requirements.txt
├── static/
│   ├── css/
│   └── js/
├── templates/
└── README.md
```

## Future improvements

- Persistent object storage for uploaded resumes.
- Expanded interview performance history and analytics.
- Automated tests for core routes and user workflows.
- Additional accessibility and usability refinements.

## Project status

LaunchPad is deployed and its core workflows have been manually checked. Features and documentation continue to evolve.

---

Built as a student portfolio project.
