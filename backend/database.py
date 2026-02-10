"""
Database setup and initialization
"""

import os
import sqlite3
from datetime import datetime, timedelta
from config import Config

def get_db_connection():
    """Create and return database connection"""
    # Ensure database directory exists
    db_dir = os.path.dirname(Config.DATABASE_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
    
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Initialize database with all required tables"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create Patients table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            phone TEXT,
            email TEXT,
            address TEXT,
            blood_group TEXT,
            emergency_contact TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create Beds table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS beds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bed_number TEXT UNIQUE NOT NULL,
            bed_type TEXT NOT NULL,
            ward_name TEXT NOT NULL,
            floor INTEGER DEFAULT 1,
            status TEXT DEFAULT 'available',
            patient_id INTEGER,
            admission_date TIMESTAMP,
            expected_discharge TIMESTAMP,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        )
    ''')
    
    # Create OPD Queue table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS opd_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_number INTEGER NOT NULL,
            patient_id INTEGER,
            patient_name TEXT NOT NULL,
            department TEXT NOT NULL,
            priority TEXT DEFAULT 'normal',
            status TEXT DEFAULT 'waiting',
            check_in_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            called_time TIMESTAMP,
            start_time TIMESTAMP,
            end_time TIMESTAMP,
            consultation_duration INTEGER,
            doctor_name TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        )
    ''')
    
    # Create Appointments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id TEXT UNIQUE NOT NULL,
            patient_id INTEGER,
            patient_name TEXT NOT NULL,
            patient_phone TEXT,
            department TEXT NOT NULL,
            doctor_name TEXT,
            appointment_date DATE NOT NULL,
            time_slot TEXT NOT NULL,
            status TEXT DEFAULT 'scheduled',
            reason TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        )
    ''')
    
    # Create Consultation History table (for moving average calculation)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS consultation_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department TEXT NOT NULL,
            doctor_name TEXT,
            duration INTEGER NOT NULL,
            patient_type TEXT DEFAULT 'regular',
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create Departments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            floor INTEGER DEFAULT 1,
            current_token INTEGER DEFAULT 0,
            avg_consultation_time INTEGER DEFAULT 10,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create Doctors table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            specialization TEXT,
            phone TEXT,
            email TEXT,
            available_days TEXT,
            available_from TEXT,
            available_to TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create Activity Log table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_type TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT,
            description TEXT,
            performed_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    
    # Initialize default data
    initialize_default_data(conn)
    
    conn.close()
    print("Database initialized successfully!")

def initialize_default_data(conn):
    """Initialize default beds, departments, and doctors"""
    cursor = conn.cursor()
    
    # Check if beds already exist
    cursor.execute("SELECT COUNT(*) FROM beds")
    if cursor.fetchone()[0] == 0:
        # Initialize beds
        bed_id = 1
        for bed_type, config in Config.BED_TYPES.items():
            for i in range(1, config['total'] + 1):
                bed_number = f"{bed_type.upper()[:3]}-{i:03d}"
                floor = (i - 1) // 10 + 1
                cursor.execute('''
                    INSERT INTO beds (bed_number, bed_type, ward_name, floor, status)
                    VALUES (?, ?, ?, ?, 'available')
                ''', (bed_number, bed_type, config['name'], floor))
                bed_id += 1
        print(f"Initialized {bed_id - 1} beds")
    
    # Check if departments already exist
    cursor.execute("SELECT COUNT(*) FROM departments")
    if cursor.fetchone()[0] == 0:
        for dept in Config.OPD_DEPARTMENTS:
            cursor.execute('''
                INSERT INTO departments (department_id, name, avg_consultation_time)
                VALUES (?, ?, ?)
            ''', (dept['id'], dept['name'], dept['avg_time']))
        print(f"Initialized {len(Config.OPD_DEPARTMENTS)} departments")
    
    # Check if doctors already exist
    cursor.execute("SELECT COUNT(*) FROM doctors")
    if cursor.fetchone()[0] == 0:
        doctors = [
            ('DOC001', 'Dr. Rajesh Kumar', 'general', 'General Physician', 'Mon,Tue,Wed,Thu,Fri', '09:00', '17:00'),
            ('DOC002', 'Dr. Priya Sharma', 'cardiology', 'Cardiologist', 'Mon,Wed,Fri', '09:00', '14:00'),
            ('DOC003', 'Dr. Amit Singh', 'orthopedic', 'Orthopedic Surgeon', 'Tue,Thu,Sat', '10:00', '16:00'),
            ('DOC004', 'Dr. Sneha Patel', 'pediatrics', 'Pediatrician', 'Mon,Tue,Wed,Thu,Fri', '09:00', '17:00'),
            ('DOC005', 'Dr. Vikram Reddy', 'dermatology', 'Dermatologist', 'Mon,Wed,Fri', '11:00', '17:00'),
            ('DOC006', 'Dr. Anita Gupta', 'neurology', 'Neurologist', 'Tue,Thu', '09:00', '15:00'),
            ('DOC007', 'Dr. Suresh Menon', 'gynecology', 'Gynecologist', 'Mon,Wed,Fri,Sat', '09:00', '14:00'),
            ('DOC008', 'Dr. Kavita Joshi', 'ophthalmology', 'Ophthalmologist', 'Mon,Tue,Thu,Fri', '10:00', '16:00'),
            ('DOC009', 'Dr. Rahul Verma', 'ent', 'ENT Specialist', 'Wed,Thu,Fri,Sat', '09:00', '17:00'),
            ('DOC010', 'Dr. Meera Nair', 'dental', 'Dentist', 'Mon,Tue,Wed,Thu,Fri', '09:00', '17:00'),
        ]
        for doc in doctors:
            cursor.execute('''
                INSERT INTO doctors (doctor_id, name, department, specialization, available_days, available_from, available_to)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', doc)
        print(f"Initialized {len(doctors)} doctors")
    
    # Initialize some sample consultation history for moving average
    cursor.execute("SELECT COUNT(*) FROM consultation_history")
    if cursor.fetchone()[0] == 0:
        import random
        for dept in Config.OPD_DEPARTMENTS:
            for _ in range(10):
                duration = dept['avg_time'] + random.randint(-3, 5)
                cursor.execute('''
                    INSERT INTO consultation_history (department, duration)
                    VALUES (?, ?)
                ''', (dept['id'], max(5, duration)))
        print("Initialized consultation history for moving average")
    
    conn.commit()

if __name__ == "__main__":
    init_database()