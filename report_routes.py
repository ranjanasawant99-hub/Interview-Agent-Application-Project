"""
Report Routes
=============
Handles final report generation, viewing, and PDF download.
"""

from flask import Blueprint, render_template, jsonify, send_file, redirect, url_for
from flask_login import login_required, current_user
from database.models import db, InterviewSession, Question, Answer, Report
from models.ai_agent import InterviewAgent
import json
import io

report_bp = Blueprint('report', __name__)


def generate_report(session_id):
    """
    ★ AGENTIC REPORT GENERATION ★
    ─────────────────────────────────────────────────────────────────────────────
    Collects all Q&A data from the session, sends to AI agent,
    which autonomously generates a comprehensive performance report.
    ─────────────────────────────────────────────────────────────────────────────
    """
    session = InterviewSession.query.get(session_id)
    if not session:
        return None

    # Collect all questions and answers
    questions = Question.query.filter_by(session_id=session_id)\
                              .order_by(Question.question_num).all()

    qa_data = []
    for q in questions:
        if q.answer:
            qa_data.append({
                'question'        : q.question_text,
                'type'            : q.question_type,
                'difficulty'      : q.difficulty,
                'answer'          : q.answer.answer_text,
                'quality_score'   : q.answer.quality_score,
                'confidence_score': q.answer.confidence_score,
                'feedback'        : q.answer.feedback
            })

    if not qa_data:
        return None

    # ── AI Agent generates the report ─────────────────────────────────────────
    agent = InterviewAgent(
        job_role   = session.job_role,
        skills     = session.skills,
        experience = session.experience_level,
        difficulty = session.difficulty
    )

    report_data = agent.generate_final_report(
        qa_data    = qa_data,
        job_role   = session.job_role,
        experience = session.experience_level
    )

    # ── Save report to database ────────────────────────────────────────────────
    # Check if report already exists (avoid duplicates)
    existing = Report.query.filter_by(session_id=session_id).first()
    if existing:
        report = existing
    else:
        report = Report(session_id=session_id)
        db.session.add(report)

    report.overall_score       = report_data.get('overall_score', 0)
    report.technical_score     = report_data.get('technical_score', 0)
    report.communication_score = report_data.get('communication_score', 0)
    report.confidence_score    = report_data.get('confidence_score', 0)
    report.strengths_json      = json.dumps(report_data.get('strengths', []))
    report.weaknesses_json     = json.dumps(report_data.get('weaknesses', []))
    report.tips_json           = json.dumps(report_data.get('tips', []))
    report.summary             = report_data.get('summary', '')

    db.session.commit()
    return report


# ── View Report Page ───────────────────────────────────────────────────────────
@report_bp.route('/view/<int:session_id>')
@login_required
def view(session_id):
    """Renders the final report page"""
    session = InterviewSession.query.get_or_404(session_id)

    if session.user_id != current_user.id:
        return redirect(url_for('interview.history'))

    report = Report.query.filter_by(session_id=session_id).first()

    # If report doesn't exist yet, generate it
    if not report:
        report = generate_report(session_id)

    if not report:
        return redirect(url_for('interview.history'))

    # Get all Q&A for display
    questions = Question.query.filter_by(session_id=session_id)\
                              .order_by(Question.question_num).all()

    return render_template('report.html',
                           session=session,
                           report=report,
                           questions=questions)


# ── Download PDF Report ────────────────────────────────────────────────────────
@report_bp.route('/download/<int:session_id>')
@login_required
def download_pdf(session_id):
    """Generates and downloads the report as a PDF file"""
    session = InterviewSession.query.get_or_404(session_id)

    if session.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403

    report = Report.query.filter_by(session_id=session_id).first()
    if not report:
        return jsonify({'error': 'Report not found'}), 404

    questions = Question.query.filter_by(session_id=session_id)\
                              .order_by(Question.question_num).all()

    # ── Generate PDF using ReportLab ───────────────────────────────────────────
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    Table, TableStyle, HRFlowable)
    from reportlab.lib.enums import TA_CENTER, TA_LEFT

    buffer = io.BytesIO()
    doc    = SimpleDocTemplate(buffer, pagesize=A4,
                               rightMargin=0.75*inch, leftMargin=0.75*inch,
                               topMargin=0.75*inch, bottomMargin=0.75*inch)

    styles  = getSampleStyleSheet()
    story   = []

    # Custom styles
    title_style = ParagraphStyle('Title', parent=styles['Title'],
                                 fontSize=22, textColor=colors.HexColor('#6C63FF'),
                                 spaceAfter=6, alignment=TA_CENTER)
    h2_style    = ParagraphStyle('H2', parent=styles['Heading2'],
                                 fontSize=14, textColor=colors.HexColor('#4A4A8A'),
                                 spaceBefore=12, spaceAfter=4)
    body_style  = ParagraphStyle('Body', parent=styles['Normal'],
                                 fontSize=10, spaceAfter=4, leading=14)
    label_style = ParagraphStyle('Label', parent=styles['Normal'],
                                 fontSize=9, textColor=colors.grey)

    # ── Header ─────────────────────────────────────────────────────────────────
    story.append(Paragraph("🤖 AI Interview Performance Report", title_style))
    story.append(Paragraph(f"Candidate: {current_user.username}", body_style))
    story.append(Paragraph(f"Role: {session.job_role}  |  Experience: {session.experience_level}", body_style))
    story.append(Paragraph(f"Skills: {session.skills}", body_style))
    story.append(Spacer(1, 0.2*inch))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#6C63FF')))
    story.append(Spacer(1, 0.15*inch))

    # ── Score Table ────────────────────────────────────────────────────────────
    story.append(Paragraph("Performance Scores", h2_style))
    score_data = [
        ['Category', 'Score', 'Rating'],
        ['Overall Score',       f"{report.overall_score:.1f}/10",       _rating(report.overall_score)],
        ['Technical Score',     f"{report.technical_score:.1f}/10",     _rating(report.technical_score)],
        ['Communication Score', f"{report.communication_score:.1f}/10", _rating(report.communication_score)],
        ['Confidence Score',    f"{report.confidence_score:.1f}/10",    _rating(report.confidence_score)],
    ]
    score_table = Table(score_data, colWidths=[2.5*inch, 1.5*inch, 2*inch])
    score_table.setStyle(TableStyle([
        ('BACKGROUND',  (0,0), (-1,0), colors.HexColor('#6C63FF')),
        ('TEXTCOLOR',   (0,0), (-1,0), colors.white),
        ('FONTNAME',    (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',    (0,0), (-1,-1), 10),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#F8F8FF'), colors.white]),
        ('GRID',        (0,0), (-1,-1), 0.5, colors.HexColor('#CCCCCC')),
        ('ALIGN',       (1,0), (-1,-1), 'CENTER'),
        ('VALIGN',      (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING',  (0,0), (-1,-1), 6),
        ('BOTTOMPADDING',(0,0), (-1,-1), 6),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 0.2*inch))

    # ── Summary ────────────────────────────────────────────────────────────────
    if report.summary:
        story.append(Paragraph("Summary", h2_style))
        story.append(Paragraph(report.summary, body_style))
        story.append(Spacer(1, 0.1*inch))

    # ── Strengths ──────────────────────────────────────────────────────────────
    if report.strengths:
        story.append(Paragraph("✅ Strengths", h2_style))
        for s in report.strengths:
            story.append(Paragraph(f"• {s}", body_style))
        story.append(Spacer(1, 0.1*inch))

    # ── Weaknesses ─────────────────────────────────────────────────────────────
    if report.weaknesses:
        story.append(Paragraph("⚠️ Areas for Improvement", h2_style))
        for w in report.weaknesses:
            story.append(Paragraph(f"• {w}", body_style))
        story.append(Spacer(1, 0.1*inch))

    # ── Tips ───────────────────────────────────────────────────────────────────
    if report.tips:
        story.append(Paragraph("💡 Improvement Tips", h2_style))
        for t in report.tips:
            story.append(Paragraph(f"• {t}", body_style))
        story.append(Spacer(1, 0.2*inch))

    # ── Q&A Detail ─────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#6C63FF')))
    story.append(Paragraph("Detailed Q&A Review", h2_style))

    for q in questions:
        if q.answer:
            story.append(Paragraph(
                f"Q{q.question_num} [{q.question_type.upper()}] — {q.question_text}",
                ParagraphStyle('QStyle', parent=styles['Normal'],
                               fontSize=10, fontName='Helvetica-Bold',
                               textColor=colors.HexColor('#4A4A8A'), spaceBefore=8)
            ))
            story.append(Paragraph(f"Your Answer: {q.answer.answer_text}", body_style))
            story.append(Paragraph(
                f"Quality: {q.answer.quality_score:.1f}/10  |  Confidence: {q.answer.confidence_score:.1f}/10",
                label_style
            ))
            if q.answer.feedback:
                story.append(Paragraph(f"Feedback: {q.answer.feedback}", body_style))
            story.append(Spacer(1, 0.05*inch))

    doc.build(story)
    buffer.seek(0)

    filename = f"interview_report_{session.job_role.replace(' ', '_')}_{session_id}.pdf"
    return send_file(buffer, as_attachment=True,
                     download_name=filename,
                     mimetype='application/pdf')


def _rating(score):
    """Convert numeric score to text rating"""
    if score >= 8:   return '⭐ Excellent'
    if score >= 6:   return '👍 Good'
    if score >= 4:   return '📈 Average'
    return '📚 Needs Work'
