"""
Database Models
===============
Defines all SQLAlchemy ORM models (database tables).

Tables:
- User          : Stores registered users
- InterviewSession : Stores each interview session metadata
- Question      : Stores questions asked in a session
- Answer        : Stores user answers with AI evaluation
- Report        : Stores final performance report per session
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import json

db = SQLAlchemy()


# ── User Model ─────────────────────────────────────────────────────────────────
class User(UserMixin, db.Model):
    """
    Stores registered user accounts.
    UserMixin provides default implementations for Flask-Login methods.
    """
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80),  unique=True, nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin      = db.Column(db.Boolean, default=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship: one user → many interview sessions
    sessions = db.relationship('InterviewSession', backref='user', lazy=True,
                               cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.username}>'


# ── Interview Session Model ────────────────────────────────────────────────────
class InterviewSession(db.Model):
    """
    Stores metadata for each interview session.
    One session = one complete interview attempt.
    """
    __tablename__ = 'interview_sessions'

    id               = db.Column(db.Integer, primary_key=True)
    user_id          = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    job_role         = db.Column(db.String(100), nullable=False)
    skills           = db.Column(db.String(500), nullable=False)   # comma-separated
    experience_level = db.Column(db.String(50),  nullable=False)   # Fresher/Junior/Mid/Senior
    status           = db.Column(db.String(20),  default='active') # active/completed
    current_q_index  = db.Column(db.Integer, default=0)            # tracks question progress
    difficulty       = db.Column(db.String(20),  default='medium') # easy/medium/hard (agentic)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at     = db.Column(db.DateTime, nullable=True)

    # Relationships
    questions = db.relationship('Question', backref='session', lazy=True,
                                cascade='all, delete-orphan')
    report    = db.relationship('Report', backref='session', uselist=False,
                                cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Session {self.id} - {self.job_role}>'


# ── Question Model ─────────────────────────────────────────────────────────────
class Question(db.Model):
    """
    Stores each question asked during an interview session.
    question_type: hr / technical / aptitude / behavioral
    """
    __tablename__ = 'questions'

    id           = db.Column(db.Integer, primary_key=True)
    session_id   = db.Column(db.Integer, db.ForeignKey('interview_sessions.id'), nullable=False)
    question_num = db.Column(db.Integer, nullable=False)   # 1, 2, 3 ...
    question_text= db.Column(db.Text,    nullable=False)
    question_type= db.Column(db.String(30), nullable=False) # hr/technical/aptitude
    difficulty   = db.Column(db.String(20), default='medium')
    asked_at     = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship: one question → one answer
    answer = db.relationship('Answer', backref='question', uselist=False,
                             cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Question {self.question_num} [{self.question_type}]>'


# ── Answer Model ───────────────────────────────────────────────────────────────
class Answer(db.Model):
    """
    Stores user's answer and AI evaluation for each question.
    This is where the AI evaluation results are persisted.
    """
    __tablename__ = 'answers'

    id                  = db.Column(db.Integer, primary_key=True)
    question_id         = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    answer_text         = db.Column(db.Text, nullable=False)
    confidence_score    = db.Column(db.Float, default=0.0)   # 0-10
    quality_score       = db.Column(db.Float, default=0.0)   # 0-10
    feedback            = db.Column(db.Text, nullable=True)  # AI improvement suggestions
    sample_answer       = db.Column(db.Text, nullable=True)  # AI-generated ideal answer
    answered_at         = db.Column(db.DateTime, default=datetime.utcnow)
    time_taken_seconds  = db.Column(db.Integer, default=0)   # answer timer

    def __repr__(self):
        return f'<Answer for Q{self.question_id} score={self.quality_score}>'


# ── Report Model ───────────────────────────────────────────────────────────────
class Report(db.Model):
    """
    Stores the final performance report generated at end of interview.
    Scores and analysis are stored as JSON strings for flexibility.
    """
    __tablename__ = 'reports'

    id                  = db.Column(db.Integer, primary_key=True)
    session_id          = db.Column(db.Integer, db.ForeignKey('interview_sessions.id'),
                                    nullable=False, unique=True)
    overall_score       = db.Column(db.Float, default=0.0)
    technical_score     = db.Column(db.Float, default=0.0)
    communication_score = db.Column(db.Float, default=0.0)
    confidence_score    = db.Column(db.Float, default=0.0)
    strengths_json      = db.Column(db.Text, default='[]')   # JSON list
    weaknesses_json     = db.Column(db.Text, default='[]')   # JSON list
    tips_json           = db.Column(db.Text, default='[]')   # JSON list
    summary             = db.Column(db.Text, nullable=True)
    generated_at        = db.Column(db.DateTime, default=datetime.utcnow)

    # Helper properties to get Python lists from JSON strings
    @property
    def strengths(self):
        return json.loads(self.strengths_json)

    @property
    def weaknesses(self):
        return json.loads(self.weaknesses_json)

    @property
    def tips(self):
        return json.loads(self.tips_json)

    def __repr__(self):
        return f'<Report session={self.session_id} score={self.overall_score}>'
