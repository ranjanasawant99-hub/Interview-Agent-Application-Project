"""
Interview Routes
================
Core interview flow endpoints:
- /interview/setup      : Interview configuration page
- /interview/start      : Start a new session (POST)
- /interview/chat/<id>  : Chat interface page
- /interview/next       : Get next question (Agentic AI decision)
- /interview/answer     : Submit answer for evaluation
- /interview/end/<id>   : End session and trigger report generation
- /interview/history    : View past sessions
"""

from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime

from database.models import db, InterviewSession, Question, Answer
from models.ai_agent import InterviewAgent

interview_bp = Blueprint('interview', __name__)


# ── Setup Page ─────────────────────────────────────────────────────────────────
@interview_bp.route('/setup')
@login_required
def setup():
    """Interview setup / configuration page"""
    return render_template('setup.html')


# ── Start New Session ──────────────────────────────────────────────────────────
@interview_bp.route('/start', methods=['POST'])
@login_required
def start():
    """
    Creates a new InterviewSession in the database.
    Called when user submits the setup form.
    """
    data = request.get_json()

    job_role   = data.get('job_role', '').strip()
    skills     = data.get('skills', '').strip()
    experience = data.get('experience', 'Fresher').strip()

    if not job_role or not skills:
        return jsonify({'success': False, 'message': 'Job role and skills are required.'}), 400

    # Create new session
    session = InterviewSession(
        user_id          = current_user.id,
        job_role         = job_role,
        skills           = skills,
        experience_level = experience,
        status           = 'active',
        difficulty       = 'medium'
    )
    db.session.add(session)
    db.session.commit()

    return jsonify({
        'success'    : True,
        'session_id' : session.id,
        'redirect'   : url_for('interview.chat', session_id=session.id)
    })


# ── Chat Interface Page ────────────────────────────────────────────────────────
@interview_bp.route('/chat/<int:session_id>')
@login_required
def chat(session_id):
    """Main interview chat interface"""
    session = InterviewSession.query.get_or_404(session_id)

    # Security: ensure session belongs to current user
    if session.user_id != current_user.id:
        return redirect(url_for('interview.setup'))

    if session.status == 'completed':
        return redirect(url_for('report.view', session_id=session_id))

    return render_template('interview.html', session=session)


# ── Get Next Question (Agentic AI Core) ───────────────────────────────────────
@interview_bp.route('/next', methods=['POST'])
@login_required
def next_question():
    """
    ★ AGENTIC AI BEHAVIOR ★
    ─────────────────────────────────────────────────────────────────────────────
    This endpoint is the heart of the agentic system.
    The AI agent:
    1. Reads conversation history (memory)
    2. Analyzes previous answer quality
    3. DECIDES next question type (hr/technical/aptitude)
    4. ADJUSTS difficulty (increase if good, decrease if weak)
    5. GENERATES a contextually relevant question
    ─────────────────────────────────────────────────────────────────────────────
    """
    data       = request.get_json()
    session_id = data.get('session_id')

    session = InterviewSession.query.get_or_404(session_id)
    if session.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403

    # Check if interview is complete (max 10 questions)
    MAX_QUESTIONS = 10
    if session.current_q_index >= MAX_QUESTIONS:
        return jsonify({'success': True, 'done': True, 'session_id': session_id})

    # ── Build conversation memory ──────────────────────────────────────────────
    # Fetch all previous Q&A pairs for this session (agent memory)
    previous_questions = Question.query.filter_by(session_id=session_id)\
                                       .order_by(Question.question_num).all()
    memory = []
    for q in previous_questions:
        entry = {'question': q.question_text, 'type': q.question_type}
        if q.answer:
            entry['answer']           = q.answer.answer_text
            entry['quality_score']    = q.answer.quality_score
            entry['confidence_score'] = q.answer.confidence_score
        memory.append(entry)

    # ── Invoke AI Agent ────────────────────────────────────────────────────────
    agent = InterviewAgent(
        job_role   = session.job_role,
        skills     = session.skills,
        experience = session.experience_level,
        difficulty = session.difficulty
    )

    result = agent.generate_next_question(
        memory        = memory,
        question_num  = session.current_q_index + 1,
        total_questions = MAX_QUESTIONS
    )

    # ── Save question to DB ────────────────────────────────────────────────────
    question = Question(
        session_id    = session_id,
        question_num  = session.current_q_index + 1,
        question_text = result['question'],
        question_type = result['type'],
        difficulty    = session.difficulty
    )
    db.session.add(question)

    # Update session difficulty (agentic adaptation)
    session.difficulty       = result.get('next_difficulty', session.difficulty)
    session.current_q_index += 1
    db.session.commit()

    return jsonify({
        'success'      : True,
        'done'         : False,
        'question_id'  : question.id,
        'question'     : result['question'],
        'question_type': result['type'],
        'question_num' : session.current_q_index,
        'difficulty'   : session.difficulty,
        'total'        : MAX_QUESTIONS
    })


# ── Submit Answer for Evaluation ──────────────────────────────────────────────
@interview_bp.route('/answer', methods=['POST'])
@login_required
def submit_answer():
    """
    ★ AGENTIC AI EVALUATION ★
    Receives user's answer, sends to AI agent for evaluation.
    AI returns: confidence score, quality score, feedback, sample answer.
    """
    data        = request.get_json()
    question_id = data.get('question_id')
    answer_text = data.get('answer', '').strip()
    time_taken  = data.get('time_taken', 0)

    if not answer_text:
        return jsonify({'success': False, 'message': 'Answer cannot be empty.'}), 400

    question = Question.query.get_or_404(question_id)
    session  = question.session

    if session.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403

    # ── AI Evaluation ──────────────────────────────────────────────────────────
    agent = InterviewAgent(
        job_role   = session.job_role,
        skills     = session.skills,
        experience = session.experience_level,
        difficulty = session.difficulty
    )

    evaluation = agent.evaluate_answer(
        question    = question.question_text,
        answer      = answer_text,
        q_type      = question.question_type,
        difficulty  = question.difficulty
    )

    # ── Save answer + evaluation ───────────────────────────────────────────────
    answer = Answer(
        question_id      = question_id,
        answer_text      = answer_text,
        confidence_score = evaluation.get('confidence_score', 5.0),
        quality_score    = evaluation.get('quality_score', 5.0),
        feedback         = evaluation.get('feedback', ''),
        sample_answer    = evaluation.get('sample_answer', ''),
        time_taken_seconds = time_taken
    )
    db.session.add(answer)

    # ── Agentic difficulty adjustment ──────────────────────────────────────────
    # If quality score > 7 → increase difficulty
    # If quality score < 4 → decrease difficulty
    quality = evaluation.get('quality_score', 5.0)
    if quality >= 7.5:
        session.difficulty = 'hard'
    elif quality <= 3.5:
        session.difficulty = 'easy'
    else:
        session.difficulty = 'medium'

    db.session.commit()

    return jsonify({
        'success'         : True,
        'confidence_score': evaluation.get('confidence_score', 5.0),
        'quality_score'   : evaluation.get('quality_score', 5.0),
        'feedback'        : evaluation.get('feedback', ''),
        'sample_answer'   : evaluation.get('sample_answer', ''),
        'next_difficulty' : session.difficulty
    })


# ── End Interview Session ──────────────────────────────────────────────────────
@interview_bp.route('/end/<int:session_id>', methods=['POST'])
@login_required
def end_session(session_id):
    """
    Marks session as completed and triggers final report generation.
    """
    session = InterviewSession.query.get_or_404(session_id)
    if session.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403

    session.status       = 'completed'
    session.completed_at = datetime.utcnow()
    db.session.commit()

    # Generate report
    from routes.report_routes import generate_report
    generate_report(session_id)

    return jsonify({
        'success'  : True,
        'redirect' : url_for('report.view', session_id=session_id)
    })


# ── Interview History ──────────────────────────────────────────────────────────
@interview_bp.route('/history')
@login_required
def history():
    """Shows all past interview sessions for the current user"""
    sessions = InterviewSession.query\
        .filter_by(user_id=current_user.id)\
        .order_by(InterviewSession.created_at.desc())\
        .all()
    return render_template('history.html', sessions=sessions)
