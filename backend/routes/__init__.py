"""
Routes module initialization
"""

from flask import Blueprint

# Create blueprints
beds_bp = Blueprint('beds', __name__, url_prefix='/api/beds')
queue_bp = Blueprint('queue', __name__, url_prefix='/api/queue')
appointments_bp = Blueprint('appointments', __name__, url_prefix='/api/appointments')
patients_bp = Blueprint('patients', __name__, url_prefix='/api/patients')