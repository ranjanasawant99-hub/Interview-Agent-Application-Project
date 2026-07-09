"""
Admin Routes
============
Admin dashboard for viewing all users, sessions, and statistics.
Only accessible to users with is_admin=True.
"""

from flask import Blueprint, render_template, redirect, url_for, jsonify
from flask_login import login_required, current_user
from database.models import db, User, InterviewSession, Report
from sqlalchemy import func

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Decorator to restrict access to admin users only"""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            return redirect(url_for('main.home'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Admin dashboard with statistics"""
    # Aggregate statistics
    total_users    = User.query.count()
    total_sessions = InterviewSession.query.count()
    completed      = InterviewSession.query.filter_by(status='completed').count()
    avg_score_row  = db.session.query(func.avg(Report.overall_score)).scalar()
    avg_score      = round(avg_score_row or 0, 1)

    # Recent sessions
    recent_sessions = InterviewSession.query\
        .order_by(InterviewSession.created_at.desc())\
        .limit(20).all()

    # All users
    users = User.query.order_by(User.created_at.desc()).all()

    stats = {
        'total_users'   : total_users,
        'total_sessions': total_sessions,
        'completed'     : completed,
        'avg_score'     : avg_score
    }

    return render_template('admin.html',
                           stats=stats,
                           recent_sessions=recent_sessions,
                           users=users)


@admin_bp.route('/api/stats')
@login_required
@admin_required
def api_stats():
    """JSON endpoint for admin stats (used by charts)"""
    # Sessions per day (last 7 days)
    from datetime import datetime, timedelta
    today = datetime.utcnow().date()
    daily = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        count = InterviewSession.query.filter(
            func.date(InterviewSession.created_at) == day
        ).count()
        daily.append({'date': str(day), 'count': count})

    return jsonify({'daily_sessions': daily})
