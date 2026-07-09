"""
AI Interview Preparation Agent - Main Application Entry Point
=============================================================
This is the main Flask application file that initializes all components
and registers all blueprints (route modules).
"""

from flask import Flask
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from dotenv import load_dotenv
import os

from database.models import db, User

# Load environment variables from .env file
load_dotenv()

# Initialize Flask extensions
bcrypt = Bcrypt()
login_manager = LoginManager()


def create_app():
    """
    Application Factory Pattern:
    Creates and configures the Flask application.
    Using factory pattern allows easy testing and multiple instances.
    """
    app = Flask(__name__)

    # ── Configuration ─────────────────────────────────────────────────────────
    app.config['SECRET_KEY'] = os.getenv(
        'SECRET_KEY', 'dev-secret-key-change-in-prod'
    )
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        'DATABASE_URL', 'sqlite:///interview_agent.db'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # ── Initialize Extensions ─────────────────────────────────────────────────
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    CORS(app)

    # Configure login manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'

    # ── User Loader for Flask-Login ───────────────────────────────────────────
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # ── Context Processor: inject current_year into every template ────────────
    from datetime import datetime

    @app.context_processor
    def inject_globals():
        return {'current_year': datetime.utcnow().year}

    # ── Register Blueprints (Route Modules) ───────────────────────────────────
    from routes.auth_routes import auth_bp
    from routes.interview_routes import interview_bp
    from routes.report_routes import report_bp
    from routes.admin_routes import admin_bp
    from routes.main_routes import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(interview_bp, url_prefix='/interview')
    app.register_blueprint(report_bp, url_prefix='/report')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    # ── Create Database Tables ────────────────────────────────────────────────
    with app.app_context():
        db.create_all()
        print("Database tables created successfully.")

    return app


# ── Run Application ───────────────────────────────────────────────────────────
if __name__ == '__main__':
    app = create_app()
    print("AI Interview Agent is running at http://127.0.0.1:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
