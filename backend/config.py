"""
Configuration settings for Hospital Management System
"""

import os

class Config:
    """Base configuration class"""
    
    # Database settings
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'hospital.db')
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{DATABASE_PATH}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Application settings
    SECRET_KEY = 'hospital-secret-key-2024'
    DEBUG = True
    
    # Hospital settings
    HOSPITAL_NAME = "City General Hospital"
    
    # Bed configuration
    BED_TYPES = {
        'general': {'total': 50, 'name': 'General Ward'},
        'icu': {'total': 20, 'name': 'ICU'},
        'emergency': {'total': 15, 'name': 'Emergency'},
        'pediatric': {'total': 25, 'name': 'Pediatric'},
        'maternity': {'total': 20, 'name': 'Maternity'},
        'surgical': {'total': 30, 'name': 'Surgical'}
    }
    
    # OPD Departments
    OPD_DEPARTMENTS = [
        {'id': 'general', 'name': 'General Medicine', 'avg_time': 10},
        {'id': 'cardiology', 'name': 'Cardiology', 'avg_time': 15},
        {'id': 'orthopedic', 'name': 'Orthopedic', 'avg_time': 12},
        {'id': 'pediatrics', 'name': 'Pediatrics', 'avg_time': 10},
        {'id': 'dermatology', 'name': 'Dermatology', 'avg_time': 8},
        {'id': 'neurology', 'name': 'Neurology', 'avg_time': 20},
        {'id': 'gynecology', 'name': 'Gynecology', 'avg_time': 15},
        {'id': 'ophthalmology', 'name': 'Ophthalmology', 'avg_time': 10},
        {'id': 'ent', 'name': 'ENT', 'avg_time': 10},
        {'id': 'dental', 'name': 'Dental', 'avg_time': 20}
    ]
    
    # Moving average settings
    MOVING_AVERAGE_WINDOW = 5  # Last 5 patients for calculation
    
    # Time slots configuration (in minutes from 9 AM)
    APPOINTMENT_START_HOUR = 9
    APPOINTMENT_END_HOUR = 17
    SLOT_DURATION = 15  # minutes


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SECRET_KEY = os.environ.get('SECRET_KEY', 'production-secret-key')