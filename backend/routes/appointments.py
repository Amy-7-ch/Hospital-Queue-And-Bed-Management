"""
Appointment Management API Routes
"""

from flask import Blueprint, request, jsonify
from datetime import datetime, date, timedelta
from database import get_db_connection
from config import Config
import uuid

appointments_bp = Blueprint('appointments', __name__, url_prefix='/api/appointments')

def generate_appointment_id():
    """Generate unique appointment ID"""
    return f"APT-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

@appointments_bp.route('/slots/<department>/<appointment_date>', methods=['GET'])
def get_available_slots(department, appointment_date):
    """Get available appointment slots for a department on a date"""
    try:
        apt_date = datetime.strptime(appointment_date, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({
            'success': False,
            'error': 'Invalid date format. Use YYYY-MM-DD'
        }), 400
    
    # Check if date is in the past
    if apt_date < date.today():
        return jsonify({
            'success': False,
            'error': 'Cannot book appointments for past dates'
        }), 400
    
    # Generate all slots
    all_slots = []
    start_hour = Config.APPOINTMENT_START_HOUR
    end_hour = Config.APPOINTMENT_END_HOUR
    slot_duration = Config.SLOT_DURATION
    
    current_time = datetime.combine(apt_date, datetime.min.time().replace(hour=start_hour))
    end_time = datetime.combine(apt_date, datetime.min.time().replace(hour=end_hour))
    
    while current_time < end_time:
        slot = current_time.strftime('%H:%M')
        all_slots.append(slot)
        current_time += timedelta(minutes=slot_duration)
    
    # Get booked slots
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT time_slot FROM appointments
        WHERE department = ? AND appointment_date = ? AND status != 'cancelled'
    ''', (department, apt_date.isoformat()))
    
    booked_slots = set(row[0] for row in cursor.fetchall())
    conn.close()
    
    # Filter available slots
    available_slots = [slot for slot in all_slots if slot not in booked_slots]
    
    # If today, filter out past slots
    if apt_date == date.today():
        current_time = datetime.now().time()
        available_slots = [slot for slot in available_slots 
                         if datetime.strptime(slot, '%H:%M').time() > current_time]
    
    return jsonify({
        'success': True,
        'data': {
            'department': department,
            'date': appointment_date,
            'available_slots': available_slots,
            'booked_slots': list(booked_slots),
            'total_slots': len(all_slots)
        }
    })

@appointments_bp.route('/book', methods=['POST'])
def book_appointment():
    """Book a new appointment"""
    data = request.get_json()
    
    if not data:
        return jsonify({
            'success': False,
            'error': 'Request body is required'
        }), 400
    
    required_fields = ['patient_name', 'department', 'appointment_date', 'time_slot']
    for field in required_fields:
        if field not in data:
            return jsonify({
                'success': False,
                'error': f'{field} is required'
            }), 400
    
    try:
        apt_date = datetime.strptime(data['appointment_date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({
            'success': False,
            'error': 'Invalid date format'
        }), 400
    
    # Check if slot is available
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id FROM appointments
        WHERE department = ? AND appointment_date = ? AND time_slot = ? AND status != 'cancelled'
    ''', (data['department'], apt_date.isoformat(), data['time_slot']))
    
    if cursor.fetchone():
        conn.close()
        return jsonify({
            'success': False,
            'error': 'This slot is already booked'
        }), 400
    
    # Create appointment
    appointment_id = generate_appointment_id()
    
    cursor.execute('''
        INSERT INTO appointments 
        (appointment_id, patient_id, patient_name, patient_phone, department,
         doctor_name, appointment_date, time_slot, reason, notes, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'scheduled')
    ''', (
        appointment_id,
        data.get('patient_id'),
        data['patient_name'],
        data.get('patient_phone'),
        data['department'],
        data.get('doctor_name'),
        apt_date.isoformat(),
        data['time_slot'],
        data.get('reason'),
        data.get('notes')
    ))
    
    conn.commit()
    
    # Get created appointment
    cursor.execute('''
        SELECT * FROM appointments WHERE appointment_id = ?
    ''', (appointment_id,))
    
    row = cursor.fetchone()
    conn.close()
    
    return jsonify({
        'success': True,
        'message': 'Appointment booked successfully',
        'data': {
            'appointment_id': appointment_id,
            'patient_name': data['patient_name'],
            'department': data['department'],
            'date': apt_date.isoformat(),
            'time_slot': data['time_slot'],
            'status': 'scheduled'
        }
    })

@appointments_bp.route('/', methods=['GET'])
def get_appointments():
    """Get appointments with filters"""
    department = request.args.get('department')
    date_filter = request.args.get('date')
    status = request.args.get('status')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = '''
        SELECT id, appointment_id, patient_id, patient_name, patient_phone,
               department, doctor_name, appointment_date, time_slot, status,
               reason, notes, created_at
        FROM appointments WHERE 1=1
    '''
    params = []
    
    if department:
        query += ' AND department = ?'
        params.append(department)
    
    if date_filter:
        query += ' AND appointment_date = ?'
        params.append(date_filter)
    
    if status:
        query += ' AND status = ?'
        params.append(status)
    
    query += ' ORDER BY appointment_date, time_slot'
    
    cursor.execute(query, params)
    
    appointments = []
    for row in cursor.fetchall():
        appointments.append({
            'id': row[0],
            'appointment_id': row[1],
            'patient_id': row[2],
            'patient_name': row[3],
            'patient_phone': row[4],
            'department': row[5],
            'doctor_name': row[6],
            'appointment_date': row[7],
            'time_slot': row[8],
            'status': row[9],
            'reason': row[10],
            'notes': row[11],
            'created_at': row[12]
        })
    
    conn.close()
    
    return jsonify({
        'success': True,
        'data': appointments,
        'count': len(appointments)
    })

@appointments_bp.route('/today', methods=['GET'])
def get_today_appointments():
    """Get today's appointments"""
    today = date.today().isoformat()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, appointment_id, patient_name, patient_phone, department,
               doctor_name, time_slot, status, reason
        FROM appointments
        WHERE appointment_date = ?
        ORDER BY time_slot
    ''', (today,))
    
    appointments = []
    for row in cursor.fetchall():
        appointments.append({
            'id': row[0],
            'appointment_id': row[1],
            'patient_name': row[2],
            'patient_phone': row[3],
            'department': row[4],
            'doctor_name': row[5],
            'time_slot': row[6],
            'status': row[7],
            'reason': row[8]
        })
    
    conn.close()
    
    return jsonify({
        'success': True,
        'data': appointments,
        'date': today,
        'count': len(appointments)
    })

@appointments_bp.route('/<appointment_id>', methods=['GET'])
def get_appointment(appointment_id):
    """Get specific appointment details"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, appointment_id, patient_id, patient_name, patient_phone,
               department, doctor_name, appointment_date, time_slot, status,
               reason, notes, created_at
        FROM appointments WHERE appointment_id = ?
    ''', (appointment_id,))
    
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return jsonify({
            'success': False,
            'error': 'Appointment not found'
        }), 404
    
    return jsonify({
        'success': True,
        'data': {
            'id': row[0],
            'appointment_id': row[1],
            'patient_id': row[2],
            'patient_name': row[3],
            'patient_phone': row[4],
            'department': row[5],
            'doctor_name': row[6],
            'appointment_date': row[7],
            'time_slot': row[8],
            'status': row[9],
            'reason': row[10],
            'notes': row[11],
            'created_at': row[12]
        }
    })

@appointments_bp.route('/<appointment_id>/cancel', methods=['POST'])
def cancel_appointment(appointment_id):
    """Cancel an appointment"""
    data = request.get_json() or {}
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE appointments
        SET status = 'cancelled', notes = ?, updated_at = ?
        WHERE appointment_id = ? AND status = 'scheduled'
    ''', (data.get('reason', 'Cancelled'), datetime.now(), appointment_id))
    
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    
    if affected == 0:
        return jsonify({
            'success': False,
            'error': 'Appointment not found or already cancelled/completed'
        }), 400
    
    return jsonify({
        'success': True,
        'message': 'Appointment cancelled successfully'
    })

@appointments_bp.route('/<appointment_id>/complete', methods=['POST'])
def complete_appointment(appointment_id):
    """Mark appointment as completed"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE appointments
        SET status = 'completed', updated_at = ?
        WHERE appointment_id = ? AND status = 'scheduled'
    ''', (datetime.now(), appointment_id))
    
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    
    if affected == 0:
        return jsonify({
            'success': False,
            'error': 'Appointment not found or not in scheduled status'
        }), 400
    
    return jsonify({
        'success': True,
        'message': 'Appointment marked as completed'
    })

@appointments_bp.route('/<appointment_id>/reschedule', methods=['POST'])
def reschedule_appointment(appointment_id):
    """Reschedule an appointment"""
    data = request.get_json()
    
    if not data or 'new_date' not in data or 'new_time_slot' not in data:
        return jsonify({
            'success': False,
            'error': 'new_date and new_time_slot are required'
        }), 400
    
    try:
        new_date = datetime.strptime(data['new_date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({
            'success': False,
            'error': 'Invalid date format'
        }), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get original appointment
    cursor.execute('''
        SELECT department FROM appointments WHERE appointment_id = ?
    ''', (appointment_id,))
    
    result = cursor.fetchone()
    if not result:
        conn.close()
        return jsonify({
            'success': False,
            'error': 'Appointment not found'
        }), 404
    
    department = result[0]
    
    # Check if new slot is available
    cursor.execute('''
        SELECT id FROM appointments
        WHERE department = ? AND appointment_date = ? AND time_slot = ? 
        AND status != 'cancelled' AND appointment_id != ?
    ''', (department, new_date.isoformat(), data['new_time_slot'], appointment_id))
    
    if cursor.fetchone():
        conn.close()
        return jsonify({
            'success': False,
            'error': 'New slot is not available'
        }), 400
    
    # Update appointment
    cursor.execute('''
        UPDATE appointments
        SET appointment_date = ?, time_slot = ?, updated_at = ?
        WHERE appointment_id = ?
    ''', (new_date.isoformat(), data['new_time_slot'], datetime.now(), appointment_id))
    
    conn.commit()
    conn.close()
    
    return jsonify({
        'success': True,
        'message': 'Appointment rescheduled successfully',
        'data': {
            'new_date': new_date.isoformat(),
            'new_time_slot': data['new_time_slot']
        }
    })