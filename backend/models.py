"""
Data models and schemas for Hospital Management System
"""

from dataclasses import dataclass, asdict
from datetime import datetime, date
from typing import Optional, List
import json

@dataclass
class Patient:
    """Patient data model"""
    id: Optional[int] = None
    patient_id: str = ""
    name: str = ""
    age: Optional[int] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    blood_group: Optional[str] = None
    emergency_contact: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def to_dict(self):
        return {k: str(v) if isinstance(v, datetime) else v for k, v in asdict(self).items()}


@dataclass
class Bed:
    """Bed data model"""
    id: Optional[int] = None
    bed_number: str = ""
    bed_type: str = ""
    ward_name: str = ""
    floor: int = 1
    status: str = "available"
    patient_id: Optional[int] = None
    patient_name: Optional[str] = None
    admission_date: Optional[datetime] = None
    expected_discharge: Optional[datetime] = None
    notes: Optional[str] = None
    
    def to_dict(self):
        data = asdict(self)
        for k, v in data.items():
            if isinstance(v, datetime):
                data[k] = v.isoformat() if v else None
        return data


@dataclass
class QueueEntry:
    """OPD Queue entry model"""
    id: Optional[int] = None
    token_number: int = 0
    patient_id: Optional[int] = None
    patient_name: str = ""
    department: str = ""
    priority: str = "normal"
    status: str = "waiting"
    check_in_time: Optional[datetime] = None
    called_time: Optional[datetime] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    consultation_duration: Optional[int] = None
    doctor_name: Optional[str] = None
    estimated_wait_time: Optional[int] = None
    position_in_queue: Optional[int] = None
    notes: Optional[str] = None
    
    def to_dict(self):
        data = asdict(self)
        for k, v in data.items():
            if isinstance(v, datetime):
                data[k] = v.isoformat() if v else None
        return data


@dataclass
class Appointment:
    """Appointment data model"""
    id: Optional[int] = None
    appointment_id: str = ""
    patient_id: Optional[int] = None
    patient_name: str = ""
    patient_phone: Optional[str] = None
    department: str = ""
    doctor_name: Optional[str] = None
    appointment_date: Optional[date] = None
    time_slot: str = ""
    status: str = "scheduled"
    reason: Optional[str] = None
    notes: Optional[str] = None
    
    def to_dict(self):
        data = asdict(self)
        for k, v in data.items():
            if isinstance(v, (datetime, date)):
                data[k] = v.isoformat() if v else None
        return data


@dataclass
class Department:
    """Department data model"""
    id: Optional[int] = None
    department_id: str = ""
    name: str = ""
    floor: int = 1
    current_token: int = 0
    avg_consultation_time: int = 10
    is_active: bool = True
    current_queue_length: int = 0
    estimated_wait_time: int = 0
    
    def to_dict(self):
        return asdict(self)


@dataclass
class Doctor:
    """Doctor data model"""
    id: Optional[int] = None
    doctor_id: str = ""
    name: str = ""
    department: str = ""
    specialization: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    available_days: Optional[str] = None
    available_from: Optional[str] = None
    available_to: Optional[str] = None
    is_active: bool = True
    
    def to_dict(self):
        return asdict(self)


@dataclass
class BedSummary:
    """Bed availability summary"""
    bed_type: str
    ward_name: str
    total: int
    available: int
    occupied: int
    reserved: int
    maintenance: int
    occupancy_rate: float
    
    def to_dict(self):
        return asdict(self)


@dataclass
class QueueStatistics:
    """Queue statistics model"""
    department: str
    department_name: str
    total_waiting: int
    total_in_consultation: int
    total_completed: int
    avg_wait_time: float
    current_token: int
    last_called_token: int
    estimated_wait_time: int
    
    def to_dict(self):
        return asdict(self)