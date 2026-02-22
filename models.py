import secrets
import string
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from database import Base


def generate_remedial_code(length: int = 8) -> str:
    """Generate a unique remedial code (8-character alphanumeric string)."""
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


class Faculty(Base):
    __tablename__ = "faculties"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    department = Column(String(100), nullable=False)

    courses = relationship("Course", back_populates="faculty")
    sessions = relationship("MakeUpSession", back_populates="faculty")


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    faculty_id = Column(Integer, ForeignKey("faculties.id"), nullable=False)

    faculty = relationship("Faculty", back_populates="courses")
    sessions = relationship("MakeUpSession", back_populates="course")


class MakeUpSession(Base):
    __tablename__ = "makeup_sessions"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    faculty_id = Column(Integer, ForeignKey("faculties.id"), nullable=False)
    session_date = Column(DateTime, nullable=False)
    remedial_code = Column(String(8), unique=True, nullable=False, default=generate_remedial_code)

    course = relationship("Course", back_populates="sessions")
    faculty = relationship("Faculty", back_populates="sessions")
    attendances = relationship("MakeUpAttendance", back_populates="session")


class MakeUpAttendance(Base):
    __tablename__ = "makeup_attendances"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("makeup_sessions.id"), nullable=False)
    student_name = Column(String(100), nullable=False)
    marked_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    session = relationship("MakeUpSession", back_populates="attendances")
