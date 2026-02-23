# Make-Up Class & Remedial Code Management System

A FastAPI web application to help faculty schedule make-up classes, automatically generate unique **remedial codes**, display **QR codes**, and allow students to **mark attendance** using those codes. Includes a simple analytics dashboard and a “smart schedule” recommendations page.

## Tech Stack

- **Backend:** FastAPI
- **Database:** SQLite (via SQLAlchemy ORM)
- **Templating/UI:** Jinja2 templates + static CSS
- **Server:** Uvicorn
- **Extras:** QR code generation, multipart form handling

## Features

### Faculty
- Create make-up sessions for a course (date/time)
- Auto-generate an **8-character remedial code**
- View all sessions (filterable)
- View session attendance
- Generate and display **QR code** for attendance marking
- Export attendance (CSV route appears present in templates/UI)

### Students
- Mark attendance by entering:
  - **Remedial code**
  - **Student name**

### Dashboard / Analytics
- Summary stats (sessions, attendance records, etc.)
- Course-wise attendance visualization
- Recent sessions list

### Smart Scheduling (AI Schedule page)
- Displays “AI” suggestions + recommended time slots (UI-driven)

## Repository Structure

- `main.py` — FastAPI app, routes, template rendering, QR streaming, startup DB init/seed
- `database.py` — SQLAlchemy engine/session setup + DB dependency
- `models.py` — ORM models + remedial code generator
- `templates/` — Jinja2 HTML pages (home, faculty pages, student attendance, dashboard, QR view, etc.)
- `static/` — Frontend assets (CSS)

## Data Model (SQLAlchemy)

- `Faculty`
- `Course` (belongs to Faculty)
- `MakeUpSession` (belongs to Course + Faculty, contains `session_date` and `remedial_code`)
- `MakeUpAttendance` (belongs to a session, contains `student_name` and timestamp)

Remedial codes are generated automatically using uppercase letters + digits.

## Setup & Run (Local)

### 1) Clone
```bash
git clone https://github.com/MasterAditya/makeup-class.git
cd makeup-class
```

### 2) Create & activate a virtual environment (recommended)
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
```

### 3) Install dependencies
```bash
pip install -r requirements.txt
```

### 4) Start the server
```bash
uvicorn main:app --reload
```

Open:
- App: http://127.0.0.1:8000
- Docs (if enabled by FastAPI default): http://127.0.0.1:8000/docs

## Default Seed Data

On startup, the app initializes the DB and seeds sample data if empty:
- Faculty (example: “Dr. Alice Johnson”, “Dr. Bob Smith”) 
- Courses (example: “Introduction to Programming”, “Data Structures”, “Calculus I”) 

Database file used by default:
- `makeup_class.db` (SQLite)

## Main Pages / Routes (High Level)

- `/` — Home
- `/faculty/create` (GET/POST) — Create a make-up session + generate code
- `/faculty/sessions` — List sessions
- `/faculty/dashboard` — Analytics dashboard
- `/faculty/smart-schedule` — Smart schedule UI
- `/student/attendance` (GET/POST) — Mark attendance

Additional faculty actions are linked from UI (attendance view, QR page, export).

## Screens (Templates)

Key templates include:
- `templates/home.html`
- `templates/faculty_create.html`
- `templates/faculty_sessions.html`
- `templates/attendance_view.html`
- `templates/qr_code.html`
- `templates/dashboard.html`
- `templates/smart_schedule.html`
- `templates/student_attendance.html`

## Notes / Customization

- To change DB location: update `DATABASE_URL` in `database.py`.
- For production: run Uvicorn with proper host/port and consider a production DB (PostgreSQL/MySQL).

## License

Add a license if you plan to distribute this project (MIT/Apache-2.0/etc.).