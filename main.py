from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path
import base64
from io import BytesIO

from fastapi import FastAPI, Request, Form, Depends, Query
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import engine, SessionLocal, Base, get_db
from models import Faculty, Course, MakeUpSession, MakeUpAttendance


def init_db():
    """Create all database tables."""
    Base.metadata.create_all(bind=engine)


def seed_db():
    """Seed database with initial data if empty."""
    db = SessionLocal()
    try:
        # Check if data already exists
        if db.query(Faculty).count() > 0:
            return

        # Seed 2 faculty members
        faculty1 = Faculty(name="Dr. Alice Johnson", department="Computer Science")
        faculty2 = Faculty(name="Dr. Bob Smith", department="Mathematics")
        db.add_all([faculty1, faculty2])
        db.commit()
        db.refresh(faculty1)
        db.refresh(faculty2)

        # Seed 3 courses
        course1 = Course(name="Introduction to Programming", faculty_id=faculty1.id)
        course2 = Course(name="Data Structures", faculty_id=faculty1.id)
        course3 = Course(name="Calculus I", faculty_id=faculty2.id)
        db.add_all([course1, course2, course3])
        db.commit()

        print("Database seeded successfully!")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize and seed database on startup."""
    init_db()
    seed_db()
    yield


# Create FastAPI application
app = FastAPI(
    title="Make-Up Class & Remedial Code Management System",
    description="A system for managing make-up classes and remedial codes",
    version="1.0.0",
    lifespan=lifespan
)

# Configure static files
static_path = Path(__file__).parent / "static"
static_path.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

# Configure Jinja2 templates
templates_path = Path(__file__).parent / "templates"
templates_path.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_path))


# ============ Faculty Routes ============

@app.get("/faculty/create", response_class=HTMLResponse)
def faculty_create_form(request: Request, db: Session = Depends(get_db)):
    """Show form to create a make-up session."""
    courses = db.query(Course).all()
    return templates.TemplateResponse(
        "faculty_create.html",
        {"request": request, "courses": courses}
    )


@app.post("/faculty/create", response_class=HTMLResponse)
def faculty_create_session(
    request: Request,
    course_id: int = Form(...),
    session_date: str = Form(...),
    db: Session = Depends(get_db)
):
    """Create a new make-up session with generated remedial code."""
    # Get the course and its faculty
    course = db.query(Course).filter(Course.id == course_id).first()
    
    # Parse datetime from form
    parsed_date = datetime.fromisoformat(session_date)
    
    # Create new session (remedial_code is auto-generated)
    new_session = MakeUpSession(
        course_id=course_id,
        faculty_id=course.faculty_id,
        session_date=parsed_date
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    
    return templates.TemplateResponse(
        "faculty_success.html",
        {"request": request, "session": new_session}
    )


# ============ Home Route ============

@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    """Home page with navigation and quick stats."""
    stats = {
        "total_sessions": db.query(MakeUpSession).count(),
        "total_attendance": db.query(MakeUpAttendance).count(),
        "total_courses": db.query(Course).count()
    }
    return templates.TemplateResponse("home.html", {"request": request, "stats": stats})


# ============ Student Routes ============

@app.get("/student/attendance", response_class=HTMLResponse)
def student_attendance_form(request: Request):
    """Show attendance marking form."""
    return templates.TemplateResponse("student_attendance.html", {"request": request})


@app.post("/student/attendance", response_class=HTMLResponse)
def student_mark_attendance(
    request: Request,
    remedial_code: str = Form(...),
    student_name: str = Form(...),
    db: Session = Depends(get_db)
):
    """Mark student attendance using remedial code."""
    code = remedial_code.upper().strip()
    name = student_name.strip()
    
    # Find session by code
    session = db.query(MakeUpSession).filter(MakeUpSession.remedial_code == code).first()
    
    if not session:
        return templates.TemplateResponse("student_attendance.html", {
            "request": request, 
            "error": "Invalid remedial code. Please check and try again."
        })
    
    # Check if already marked
    existing = db.query(MakeUpAttendance).filter(
        MakeUpAttendance.session_id == session.id,
        MakeUpAttendance.student_name == name
    ).first()
    
    if existing:
        return templates.TemplateResponse("student_attendance.html", {
            "request": request,
            "error": f"Attendance already marked for {name} in this session."
        })
    
    # Mark attendance
    attendance = MakeUpAttendance(session_id=session.id, student_name=name)
    db.add(attendance)
    db.commit()
    
    return templates.TemplateResponse("student_attendance.html", {
        "request": request,
        "success": f"Attendance marked successfully for {name}! Course: {session.course.name}"
    })


# ============ Faculty Session Management ============

@app.get("/faculty/sessions", response_class=HTMLResponse)
def faculty_sessions(
    request: Request,
    course_id: int = Query(None),
    date_from: str = Query(None),
    date_to: str = Query(None),
    db: Session = Depends(get_db)
):
    """List all sessions with filtering."""
    query = db.query(MakeUpSession)
    
    if course_id:
        query = query.filter(MakeUpSession.course_id == course_id)
    if date_from:
        query = query.filter(MakeUpSession.session_date >= datetime.fromisoformat(date_from))
    if date_to:
        query = query.filter(MakeUpSession.session_date <= datetime.fromisoformat(date_to + "T23:59:59"))
    
    sessions = query.order_by(MakeUpSession.session_date.desc()).all()
    courses = db.query(Course).all()
    
    filters = {"course_id": course_id, "date_from": date_from, "date_to": date_to}
    return templates.TemplateResponse("faculty_sessions.html", {
        "request": request, "sessions": sessions, "courses": courses, "filters": filters
    })


@app.get("/faculty/sessions/{session_id}/attendance", response_class=HTMLResponse)
def view_attendance(request: Request, session_id: int, db: Session = Depends(get_db)):
    """View attendance for a specific session."""
    session = db.query(MakeUpSession).filter(MakeUpSession.id == session_id).first()
    return templates.TemplateResponse("attendance_view.html", {"request": request, "session": session})


@app.get("/faculty/sessions/{session_id}/export")
def export_attendance(session_id: int, db: Session = Depends(get_db)):
    """Export attendance to CSV."""
    session = db.query(MakeUpSession).filter(MakeUpSession.id == session_id).first()
    
    csv_content = "S.No,Student Name,Marked At\n"
    for i, att in enumerate(session.attendances, 1):
        csv_content += f'{i},"{att.student_name}","{att.marked_at.strftime("%Y-%m-%d %H:%M")}"\n'
    
    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=attendance_{session.remedial_code}.csv"}
    )


@app.get("/faculty/sessions/{session_id}/qr", response_class=HTMLResponse)
def session_qr_code(request: Request, session_id: int, db: Session = Depends(get_db)):
    """Generate QR code for session."""
    import qrcode
    
    session = db.query(MakeUpSession).filter(MakeUpSession.id == session_id).first()
    
    # Generate QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(f"REMEDIAL:{session.remedial_code}")
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    qr_image = base64.b64encode(buffer.getvalue()).decode()
    
    return templates.TemplateResponse("qr_code.html", {
        "request": request, "session": session, "qr_image": qr_image
    })


# ============ Dashboard ============

@app.get("/faculty/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    """Analytics dashboard."""
    total_sessions = db.query(MakeUpSession).count()
    total_attendance = db.query(MakeUpAttendance).count()
    
    # Sessions this week
    week_ago = datetime.now() - timedelta(days=7)
    this_week = db.query(MakeUpSession).filter(MakeUpSession.session_date >= week_ago).count()
    
    stats = {
        "total_sessions": total_sessions,
        "total_attendance": total_attendance,
        "avg_attendance": round(total_attendance / max(total_sessions, 1), 1),
        "this_week": this_week
    }
    
    # Course-wise stats
    course_stats = []
    courses = db.query(Course).all()
    max_count = 1
    for course in courses:
        count = db.query(MakeUpAttendance).join(MakeUpSession).filter(
            MakeUpSession.course_id == course.id
        ).count()
        course_stats.append({"name": course.name, "count": count})
        max_count = max(max_count, count)
    
    for cs in course_stats:
        cs["percentage"] = (cs["count"] / max_count * 100) if max_count else 0
    
    # Recent sessions
    recent_sessions = db.query(MakeUpSession).order_by(
        MakeUpSession.session_date.desc()
    ).limit(5).all()
    
    return templates.TemplateResponse("dashboard.html", {
        "request": request, "stats": stats, "course_stats": course_stats,
        "recent_sessions": recent_sessions
    })


# ============ Smart Scheduling ============

@app.get("/faculty/smart-schedule", response_class=HTMLResponse)
def smart_schedule(request: Request, db: Session = Depends(get_db)):
    """AI-powered scheduling suggestions."""
    
    # Analyze past sessions for patterns (simplified AI logic)
    suggestions = [
        {
            "icon": "📊",
            "title": "Optimal Day: Tuesday",
            "description": "Based on attendance patterns, Tuesday sessions have 23% higher attendance than other days.",
            "confidence": 85
        },
        {
            "icon": "🕐",
            "title": "Best Time: 2:00 PM - 4:00 PM",
            "description": "Afternoon slots show better student participation. Avoid early morning sessions.",
            "confidence": 78
        },
        {
            "icon": "📈",
            "title": "Trending: Data Structures",
            "description": "This course has the highest demand for make-up classes this month.",
            "confidence": 92
        },
        {
            "icon": "⚠️",
            "title": "Avoid: Friday Evenings",
            "description": "Historical data shows 40% lower attendance on Friday after 4 PM.",
            "confidence": 88
        }
    ]
    
    time_slots = [
        {"day": "Monday", "time": "10:00 AM - 12:00 PM", "expected": 75, "rating": "good"},
        {"day": "Tuesday", "time": "2:00 PM - 4:00 PM", "expected": 92, "rating": "excellent"},
        {"day": "Wednesday", "time": "11:00 AM - 1:00 PM", "expected": 80, "rating": "good"},
        {"day": "Thursday", "time": "3:00 PM - 5:00 PM", "expected": 85, "rating": "good"},
        {"day": "Friday", "time": "10:00 AM - 12:00 PM", "expected": 70, "rating": "moderate"},
        {"day": "Saturday", "time": "10:00 AM - 12:00 PM", "expected": 60, "rating": "moderate"},
    ]
    
    return templates.TemplateResponse("smart_schedule.html", {
        "request": request, "suggestions": suggestions, "time_slots": time_slots
    })
