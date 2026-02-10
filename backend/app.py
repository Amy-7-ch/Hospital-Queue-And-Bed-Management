"""
Hospital Queue and Bed Management System
Main Application Entry Point
"""

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import os
import sys

# Add the backend directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import configuration
from config import Config

# Initialize database BEFORE importing routes and services
from database import init_database
print("Initializing database...")
init_database()

# Now import everything else that depends on the database
from routes.beds import beds_bp
from routes.queue import queue_bp
from routes.appointments import appointments_bp
from routes.patients import patients_bp

# Import services for real-time updates
from services.queue_service import QueueService
from services.bed_service import BedService

# Re-initialize the wait time calculator after database is ready
from utils.moving_average import initialize_calculator
initialize_calculator()

# Initialize Flask app
app = Flask(__name__, static_folder='../frontend', static_url_path='')
app.config.from_object(Config)

# Enable CORS for all routes
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Initialize SocketIO for real-time updates
socketio = SocketIO(app, cors_allowed_origins="*")

# Register blueprints
app.register_blueprint(beds_bp)
app.register_blueprint(queue_bp)
app.register_blueprint(appointments_bp)
app.register_blueprint(patients_bp)

# ============================================
# STATIC FILE SERVING
# ============================================

@app.route('/')
def index():
    """Serve the main frontend page"""
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/admin')
def admin():
    """Serve the admin dashboard"""
    return send_from_directory(app.static_folder, 'admin.html')

@app.route('/dashboard')
def dashboard():
    """Serve the public dashboard"""
    return send_from_directory(app.static_folder, 'dashboard.html')

@app.route('/<path:path>')
def static_files(path):
    """Serve static files"""
    return send_from_directory(app.static_folder, path)

# ============================================
# API HEALTH CHECK AND INFO
# ============================================

@app.route('/api/health', methods=['GET'])
def health_check():
    """API health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'Hospital Management System',
        'version': '1.0.0'
    })

@app.route('/api/info', methods=['GET'])
def api_info():
    """API information endpoint"""
    return jsonify({
        'name': 'Hospital Queue and Bed Management API',
        'version': '1.0.0',
        'hospital': Config.HOSPITAL_NAME,
        'endpoints': {
            'beds': '/api/beds',
            'queue': '/api/queue',
            'appointments': '/api/appointments',
            'patients': '/api/patients'
        }
    })

@app.route('/api/dashboard-data', methods=['GET'])
def get_dashboard_data():
    """Get all dashboard data in one call"""
    from services.waiting_time_calculator import WaitingTimeService
    
    bed_summary = BedService.get_overall_summary()
    queue_stats = QueueService.get_queue_statistics()
    wait_times = WaitingTimeService.get_all_departments_wait_time()
    
    return jsonify({
        'success': True,
        'data': {
            'beds': bed_summary,
            'queues': [s.to_dict() for s in queue_stats],
            'wait_times': wait_times,
            'timestamp': str(__import__('datetime').datetime.now())
        }
    })

# ============================================
# WEBSOCKET EVENTS FOR REAL-TIME UPDATES
# ============================================

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print('Client connected')
    emit('connected', {'message': 'Connected to Hospital Management System'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print('Client disconnected')

@socketio.on('request_update')
def handle_update_request(data):
    """Handle update request from client"""
    update_type = data.get('type', 'all')
    
    if update_type in ['all', 'beds']:
        bed_summary = BedService.get_overall_summary()
        emit('bed_update', bed_summary)
    
    if update_type in ['all', 'queue']:
        queue_stats = QueueService.get_queue_statistics()
        emit('queue_update', [s.to_dict() for s in queue_stats])

def broadcast_update(update_type, data):
    """Broadcast update to all connected clients"""
    socketio.emit(f'{update_type}_update', data)

# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'success': False,
        'error': 'Resource not found'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500

@app.errorhandler(400)
def bad_request(error):
    """Handle 400 errors"""
    return jsonify({
        'success': False,
        'error': 'Bad request'
    }), 400

# ============================================
# APPLICATION STARTUP
# ============================================

def create_app():
    """Application factory"""
    return app

if __name__ == '__main__':
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║     HOSPITAL QUEUE AND BED MANAGEMENT SYSTEM                 ║
    ║                                                              ║
    ║     Server running at: http://localhost:5000                 ║
    ║     API Documentation: http://localhost:5000/api/info        ║
    ║     Admin Panel: http://localhost:5000/admin                 ║
    ║     Public Dashboard: http://localhost:5000/dashboard        ║
    ║                                                              ║
    ║     Press Ctrl+C to stop the server                          ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Run with SocketIO for real-time updates
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)