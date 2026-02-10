"""
Bed Management API Routes
"""

from flask import Blueprint, request, jsonify
from services.bed_service import BedService

beds_bp = Blueprint('beds', __name__, url_prefix='/api/beds')

@beds_bp.route('/', methods=['GET'])
def get_all_beds():
    """Get all beds"""
    bed_type = request.args.get('type')
    
    if bed_type:
        beds = BedService.get_beds_by_type(bed_type)
    else:
        beds = BedService.get_all_beds()
    
    return jsonify({
        'success': True,
        'data': [bed.to_dict() for bed in beds],
        'count': len(beds)
    })

@beds_bp.route('/summary', methods=['GET'])
def get_bed_summary():
    """Get bed availability summary"""
    summary = BedService.get_overall_summary()
    return jsonify({
        'success': True,
        'data': summary
    })

@beds_bp.route('/available', methods=['GET'])
def get_available_beds():
    """Get available beds"""
    bed_type = request.args.get('type')
    beds = BedService.get_available_beds(bed_type)
    
    return jsonify({
        'success': True,
        'data': [bed.to_dict() for bed in beds],
        'count': len(beds)
    })

@beds_bp.route('/discharges-today', methods=['GET'])
def get_discharges_today():
    """Get beds with expected discharge today"""
    beds = BedService.get_discharges_today()
    
    return jsonify({
        'success': True,
        'data': [bed.to_dict() for bed in beds],
        'count': len(beds)
    })

@beds_bp.route('/<int:bed_id>', methods=['GET'])
def get_bed(bed_id):
    """Get specific bed details"""
    bed = BedService.get_bed(bed_id)
    
    if not bed:
        return jsonify({
            'success': False,
            'error': 'Bed not found'
        }), 404
    
    return jsonify({
        'success': True,
        'data': bed.to_dict()
    })

@beds_bp.route('/<int:bed_id>/allocate', methods=['POST'])
def allocate_bed(bed_id):
    """Allocate bed to patient"""
    data = request.get_json()
    
    if not data or 'patient_id' not in data:
        return jsonify({
            'success': False,
            'error': 'patient_id is required'
        }), 400
    
    bed = BedService.allocate_bed(
        bed_id=bed_id,
        patient_id=data['patient_id'],
        expected_days=data.get('expected_days', 3),
        notes=data.get('notes')
    )
    
    if not bed:
        return jsonify({
            'success': False,
            'error': 'Bed not available for allocation'
        }), 400
    
    return jsonify({
        'success': True,
        'message': 'Bed allocated successfully',
        'data': bed.to_dict()
    })

@beds_bp.route('/<int:bed_id>/release', methods=['POST'])
def release_bed(bed_id):
    """Release bed (discharge patient)"""
    data = request.get_json() or {}
    
    bed = BedService.release_bed(bed_id, notes=data.get('notes'))
    
    if not bed:
        return jsonify({
            'success': False,
            'error': 'Bed not found'
        }), 404
    
    return jsonify({
        'success': True,
        'message': 'Bed released successfully',
        'data': bed.to_dict()
    })

@beds_bp.route('/<int:bed_id>/reserve', methods=['POST'])
def reserve_bed(bed_id):
    """Reserve bed for upcoming admission"""
    data = request.get_json() or {}
    
    bed = BedService.reserve_bed(bed_id, notes=data.get('notes'))
    
    if not bed:
        return jsonify({
            'success': False,
            'error': 'Bed not available for reservation'
        }), 400
    
    return jsonify({
        'success': True,
        'message': 'Bed reserved successfully',
        'data': bed.to_dict()
    })

@beds_bp.route('/<int:bed_id>/maintenance', methods=['POST'])
def set_maintenance(bed_id):
    """Set bed to maintenance"""
    data = request.get_json() or {}
    
    bed = BedService.set_maintenance(bed_id, notes=data.get('notes'))
    
    if not bed:
        return jsonify({
            'success': False,
            'error': 'Bed not found'
        }), 404
    
    return jsonify({
        'success': True,
        'message': 'Bed set to maintenance',
        'data': bed.to_dict()
    })