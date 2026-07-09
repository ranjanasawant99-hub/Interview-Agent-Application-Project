"""
Main Routes
===========
Handles the home page and general navigation.
"""

from flask import Blueprint, render_template
from flask_login import current_user
from datetime import datetime

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def home():
    """Home / Landing page"""
    return render_template('home.html', user=current_user, current_year=datetime.utcnow().year)
