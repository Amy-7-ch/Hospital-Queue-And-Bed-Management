"""
Patient Management API Routes
"""

from flask import Blueprint, request, jsonify
from datetime import datetime
from database import get_db_connection
import uuid

patients_bp = Blueprint('patients', __name__, url_prefix='/api/patients')

def generate_patient_id():
    """Generate unique patient ID"""
    return f"PAT-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

@patients_bp.route('/', methods=['GET'])
def get_patients():
    """Get all patients with optional search"""
    search = request.args.get('search', '')
    limit = request.args.get('limit', 100, type=int)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if search:
        cursor.execute('''
            SELECT id, patient_id, name, age, gender, phone, email, blood_group
            FROM patients
            WHERE name LIKE ? OR patient_id LIKE ? OR phone LIKE ?
            ORDER BY name
            LIMIT ?
        ''', (f'%{search}%', f'%{search}%', f'%{search}%', limit))
    else:
        cursor.execute('''
            SELECT id, patient_id, name, age, gender, phone, email, blood_group
            FROM patients
            ORDER BY created_at DESC
            LIMIT ?
        ''', (limit,))
    
    patients = []
    for row in cursor.fetchall():
        patients.append({
            'id': row[0],
            'patient_id': row[1],
            'name': row[2],
            'age': row[3],
            'gender': row[4],
            'phone': row[5],
            'email': row[6],
            'blood_group': row[7]
        })
    
    conn.close()
    
    return jsonify({
        'success': True,
        'data': patients,
        'count': len(patients)
    })

@patients_bp.route('/<patient_id>', methods=['GET'])
def get_patient(patient_id):
    """Get patient details"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, patient_id, name, age, gender, phone, email, address,
               blood_group, emergency_contact, created_at
        FROM patients WHERE patient_id = ?
    ''', (patient_id,))
    
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return jsonify({
            'success': False,
            'error': 'Patient not found'
        }), 404
    
    return jsonify({
        'success': True,
        'data': {
            'id': row[0],
            'patient_id': row[1],
            'name': row[2],
            'age': row[3],
            'gender': row[4],
            'phone': row[5],
            'email': row[6],
            'address': row[7],
            'blood_group': row[8],
            'emergency_contact': row[9],
            'created_at': row[10]
        }
    })

@patients_bp.route('/register', methods=['POST'])
def register_patient():
    """Register new patient"""
    data = request.get_json()
    
    if not data or 'name' not in data:
        return jsonify({
            'success': False,
            'error': 'Patient name is required'
        }), 400
    
    patient_id = generate_patient_id()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO patients 
        (patient_id, name, age, gender, phone, email, address, blood_group, emergency_contact)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        patient_id,
        data['name'],
        data.get('age'),
        data.get('gender'),
        data.get('phone'),
        data.get('email'),
        data.get('address'),
        data.get('blood_group'),
        data.get('emergency_contact')
    ))
    
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return jsonify({
        'success': True,
        'message': 'Patient registered successfully',
        'data': {
            'id': new_id,
            'patient_id': patient_id,
            'name': data['name']
        }
    })

@patients_bp.route('/<patient_id>', methods=['PUT'])
def update_patient(patient_id):
    """Update patient details"""
    data = request.get_json()
    
    if not data:
        return jsonify({
            'success': False,
            'error': 'Request body is required'
        }), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Build update query dynamically
    updates = []
    params = []
    
    allowed_fields = ['name', 'age', 'gender', 'phone', 'email', 'address', 
                      'blood_group', 'emergency_contact']
    
    for field in allowed_fields:
        if field in data:
            updates.append(f'{field} = ?')
            params.append(data[field])
    
    if not updates:
        conn.close()
        return jsonify({
            'success': False,
            'error': 'No valid fields to update'
        }), 400
    
    updates.append('updated_at = ?')
    params.append(datetime.now())
    params.append(patient_id)
    
    cursor.execute(f'''
        UPDATE patients SET {', '.join(updates)}
        WHERE patient_id = ?
    ''', params)
    
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    
    if affected == 0:
        return jsonify({
            'success': False,
            'error': 'Patient not found'
        }), 404
    
    return jsonify({
        'success': True,
        'message': 'Patient updated successfully'
    })

@patients_bp.route('/<patient_id>/history', methods=['GET'])
def get_patient_history(patient_id):
    """Get patient's visit history"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get patient ID
    cursor.execute('SELECT id FROM patients WHERE patient_id = ?', (patient_id,))
    result = cursor.fetchone()
    
    if not result:
        conn.close()
        return jsonify({
            'success': False,
            'error': 'Patient not found'
        }), 404
    
    internal_id = result[0]
    
    # Get OPD visits
    cursor.execute('''
        SELECT token_number, department, check_in_time, status, doctor_name, notes
        FROM opd_queue
        WHERE patient_id = ?
        ORDER BY check_in_time DESC
        LIMIT 50
    ''', (internal_id,))
    
    opd_visits = []
    for row in cursor.fetchall():
        opd_visits.append({
            'token_number': row[0],
            'department': row[1],
            'date': row[2],
            'status': row[3],
            'doctor': row[4],
            'notes': row[5]
        })
    
    # Get appointments
    cursor.execute('''
        SELECT appointment_id, department, appointment_date, time_slot, status, doctor_name
        FROM appointments
        WHERE patient_id = ?
        ORDER BY appointment_date DESC
        LIMIT 50
    ''', (internal_id,))
    
    appointments = []
    for row in cursor.fetchall():
        appointments.append({
            'appointment_id': row[0],
            'department': row[1],
            'date': row[2],
            'time_slot': row[3],
            'status': row[4],
            'doctor': row[5]
        })
    
    conn.close()
    
    return jsonify({
        'success': True,
        'data': {
            'patient_id': patient_id,
            'opd_visits': opd_visits,
            'appointments': appointments
        }
    })