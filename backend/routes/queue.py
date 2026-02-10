"""
Queue Management API Routes
"""

from flask import Blueprint, request, jsonify
from services.queue_service import QueueService
from services.waiting_time_calculator import WaitingTimeService
from config import Config

queue_bp = Blueprint('queue', __name__, url_prefix='/api/queue')

@queue_bp.route('/departments', methods=['GET'])
def get_departments():
    """Get all OPD departments"""
    return jsonify({
        'success': True,
        'data': Config.OPD_DEPARTMENTS
    })

@queue_bp.route('/add', methods=['POST'])
def add_to_queue():
    """Add patient to OPD queue"""
    data = request.get_json()
    
    if not data:
        return jsonify({
            'success': False,
            'error': 'Request body is required'
        }), 400
    
    required_fields = ['patient_name', 'department']
    for field in required_fields:
        if field not in data:
            return jsonify({
                'success': False,
                'error': f'{field} is required'
            }), 400
    
    entry = QueueService.add_to_queue(
        patient_name=data['patient_name'],
        department=data['department'],
        priority=data.get('priority', 'normal'),
        patient_id=data.get('patient_id'),
        doctor_name=data.get('doctor_name')
    )
    
    return jsonify({
        'success': True,
        'message': 'Added to queue successfully',
        'data': entry.to_dict()
    })

@queue_bp.route('/<department>', methods=['GET'])
def get_department_queue(department):
    """Get queue for a specific department"""
    entries = QueueService.get_department_queue(department)
    
    return jsonify({
        'success': True,
        'data': [entry.to_dict() for entry in entries],
        'count': len(entries)
    })

@queue_bp.route('/all', methods=['GET'])
def get_all_queues():
    """Get queues for all departments"""
    queues = QueueService.get_all_queues()
    
    result = {}
    for dept, entries in queues.items():
        result[dept] = [entry.to_dict() for entry in entries]
    
    return jsonify({
        'success': True,
        'data': result
    })

@queue_bp.route('/entry/<int:entry_id>', methods=['GET'])
def get_queue_entry(entry_id):
    """Get specific queue entry"""
    entry = QueueService.get_queue_entry(entry_id)
    
    if not entry:
        return jsonify({
            'success': False,
            'error': 'Queue entry not found'
        }), 404
    
    return jsonify({
        'success': True,
        'data': entry.to_dict()
    })

@queue_bp.route('/<department>/call-next', methods=['POST'])
def call_next_patient(department):
    """Call next patient in department queue"""
    entry = QueueService.call_next_patient(department)
    
    if not entry:
        return jsonify({
            'success': False,
            'error': 'No patients waiting in queue'
        }), 404
    
    return jsonify({
        'success': True,
        'message': f'Calling token {entry.token_number}',
        'data': entry.to_dict()
    })

@queue_bp.route('/entry/<int:entry_id>/start', methods=['POST'])
def start_consultation(entry_id):
    """Start consultation for patient"""
    entry = QueueService.start_consultation(entry_id)
    
    if not entry:
        return jsonify({
            'success': False,
            'error': 'Queue entry not found'
        }), 404
    
    return jsonify({
        'success': True,
        'message': 'Consultation started',
        'data': entry.to_dict()
    })

@queue_bp.route('/entry/<int:entry_id>/complete', methods=['POST'])
def complete_consultation(entry_id):
    """Complete consultation"""
    data = request.get_json() or {}
    
    entry = QueueService.complete_consultation(entry_id, notes=data.get('notes'))
    
    if not entry:
        return jsonify({
            'success': False,
            'error': 'Queue entry not found or consultation not started'
        }), 404
    
    return jsonify({
        'success': True,
        'message': 'Consultation completed',
        'data': entry.to_dict()
    })

@queue_bp.route('/entry/<int:entry_id>/cancel', methods=['POST'])
def cancel_queue_entry(entry_id):
    """Cancel queue entry"""
    data = request.get_json() or {}
    
    success = QueueService.cancel_queue_entry(entry_id, reason=data.get('reason'))
    
    if not success:
        return jsonify({
            'success': False,
            'error': 'Cannot cancel this entry'
        }), 400
    
    return jsonify({
        'success': True,
        'message': 'Queue entry cancelled'
    })

@queue_bp.route('/statistics', methods=['GET'])
def get_queue_statistics():
    """Get queue statistics"""
    department = request.args.get('department')
    stats = QueueService.get_queue_statistics(department)
    
    return jsonify({
        'success': True,
        'data': [s.to_dict() for s in stats]
    })

@queue_bp.route('/wait-time/<department>', methods=['GET'])
def get_wait_time(department):
    """Get current wait time for department"""
    wait_info = WaitingTimeService.get_current_wait_time(department)
    
    return jsonify({
        'success': True,
        'data': wait_info
    })

@queue_bp.route('/wait-time/all', methods=['GET'])
def get_all_wait_times():
    """Get wait times for all departments"""
    wait_times = WaitingTimeService.get_all_departments_wait_time()
    
    return jsonify({
        'success': True,
        'data': wait_times
    })

@queue_bp.route('/wait-time/patient/<int:entry_id>', methods=['GET'])
def get_patient_wait_time(entry_id):
    """Get wait time for specific patient"""
    wait_info = WaitingTimeService.get_patient_wait_time(entry_id)
    
    return jsonify({
        'success': True,
        'data': wait_info
    })

@queue_bp.route('/moving-average-stats', methods=['GET'])
def get_moving_average_stats():
    """Get moving average statistics"""
    stats = WaitingTimeService.get_moving_average_stats()
    
    return jsonify({
        'success': True,
        'data': stats
    })

@queue_bp.route('/peak-hours', methods=['GET'])
def get_peak_hours():
    """Get peak hours analysis"""
    department = request.args.get('department')
    analysis = WaitingTimeService.get_peak_hours_analysis(department)
    
    return jsonify({
        'success': True,
        'data': analysis
    })