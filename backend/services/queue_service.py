"""
Queue Management Service
Handles OPD queue operations
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from database import get_db_connection
from models import QueueEntry, QueueStatistics

class QueueService:
    """Service for managing OPD queues"""
    
    @staticmethod
    def _get_wait_time_calculator():
        """Get wait time calculator instance"""
        from utils.moving_average import wait_time_calculator, initialize_calculator
        if wait_time_calculator is None:
            return initialize_calculator()
        return wait_time_calculator
    
    @staticmethod
    def get_next_token(department: str) -> int:
        """Get next token number for a department"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get today's max token for the department
        today = datetime.now().date().isoformat()
        cursor.execute('''
            SELECT MAX(token_number) FROM opd_queue
            WHERE department = ? AND DATE(check_in_time) = ?
        ''', (department, today))
        
        result = cursor.fetchone()[0]
        next_token = (result or 0) + 1
        
        conn.close()
        return next_token
    
    @staticmethod
    def add_to_queue(patient_name: str, department: str, 
                     priority: str = "normal", patient_id: int = None,
                     doctor_name: str = None) -> QueueEntry:
        """Add a patient to the OPD queue"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        token_number = QueueService.get_next_token(department)
        check_in_time = datetime.now()
        
        cursor.execute('''
            INSERT INTO opd_queue 
            (token_number, patient_id, patient_name, department, priority, 
             status, check_in_time, doctor_name)
            VALUES (?, ?, ?, ?, ?, 'waiting', ?, ?)
        ''', (token_number, patient_id, patient_name, department, 
              priority, check_in_time, doctor_name))
        
        entry_id = cursor.lastrowid
        conn.commit()
        
        # Get queue position and estimated wait time
        position = QueueService.get_queue_position(department, entry_id)
        calculator = QueueService._get_wait_time_calculator()
        estimated_wait = calculator.estimate_wait_time(department, position) if calculator else position * 10
        
        conn.close()
        
        entry = QueueEntry(
            id=entry_id,
            token_number=token_number,
            patient_id=patient_id,
            patient_name=patient_name,
            department=department,
            priority=priority,
            status="waiting",
            check_in_time=check_in_time,
            doctor_name=doctor_name,
            estimated_wait_time=estimated_wait,
            position_in_queue=position
        )
        
        return entry
    
    @staticmethod
    def get_queue_position(department: str, entry_id: int) -> int:
        """Get position in queue for a specific entry"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        today = datetime.now().date().isoformat()
        cursor.execute('''
            SELECT COUNT(*) + 1 FROM opd_queue
            WHERE department = ? 
            AND DATE(check_in_time) = ?
            AND status = 'waiting'
            AND id < ?
            ORDER BY 
                CASE priority 
                    WHEN 'emergency' THEN 1 
                    WHEN 'high' THEN 2 
                    WHEN 'normal' THEN 3 
                END,
                check_in_time
        ''', (department, today, entry_id))
        
        position = cursor.fetchone()[0]
        conn.close()
        
        return position
    
    @staticmethod
    def get_department_queue(department: str) -> List[QueueEntry]:
        """Get all patients in queue for a department"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        today = datetime.now().date().isoformat()
        cursor.execute('''
            SELECT id, token_number, patient_id, patient_name, department,
                   priority, status, check_in_time, called_time, start_time,
                   end_time, consultation_duration, doctor_name, notes
            FROM opd_queue
            WHERE department = ? AND DATE(check_in_time) = ?
            ORDER BY 
                CASE status
                    WHEN 'in_consultation' THEN 1
                    WHEN 'called' THEN 2
                    WHEN 'waiting' THEN 3
                    WHEN 'completed' THEN 4
                    WHEN 'cancelled' THEN 5
                END,
                CASE priority 
                    WHEN 'emergency' THEN 1 
                    WHEN 'high' THEN 2 
                    WHEN 'normal' THEN 3 
                END,
                check_in_time
        ''', (department, today))
        
        entries = []
        position = 0
        calculator = QueueService._get_wait_time_calculator()
        
        for row in cursor.fetchall():
            entry = QueueEntry(
                id=row[0],
                token_number=row[1],
                patient_id=row[2],
                patient_name=row[3],
                department=row[4],
                priority=row[5],
                status=row[6],
                check_in_time=datetime.fromisoformat(row[7]) if row[7] else None,
                called_time=datetime.fromisoformat(row[8]) if row[8] else None,
                start_time=datetime.fromisoformat(row[9]) if row[9] else None,
                end_time=datetime.fromisoformat(row[10]) if row[10] else None,
                consultation_duration=row[11],
                doctor_name=row[12],
                notes=row[13]
            )
            
            if entry.status == 'waiting':
                position += 1
                entry.position_in_queue = position
                if calculator:
                    entry.estimated_wait_time = calculator.estimate_wait_time(department, position)
                else:
                    entry.estimated_wait_time = position * 10
            
            entries.append(entry)
        
        conn.close()
        return entries
    
    @staticmethod
    def get_all_queues() -> Dict[str, List[QueueEntry]]:
        """Get queues for all departments"""
        from config import Config
        
        all_queues = {}
        for dept in Config.OPD_DEPARTMENTS:
            all_queues[dept['id']] = QueueService.get_department_queue(dept['id'])
        
        return all_queues
    
    @staticmethod
    def call_next_patient(department: str) -> Optional[QueueEntry]:
        """Call the next patient in queue"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        today = datetime.now().date().isoformat()
        
        # Find next waiting patient (priority first, then FIFO)
        cursor.execute('''
            SELECT id FROM opd_queue
            WHERE department = ? 
            AND DATE(check_in_time) = ?
            AND status = 'waiting'
            ORDER BY 
                CASE priority 
                    WHEN 'emergency' THEN 1 
                    WHEN 'high' THEN 2 
                    WHEN 'normal' THEN 3 
                END,
                check_in_time
            LIMIT 1
        ''', (department, today))
        
        result = cursor.fetchone()
        if not result:
            conn.close()
            return None
        
        entry_id = result[0]
        called_time = datetime.now()
        
        cursor.execute('''
            UPDATE opd_queue
            SET status = 'called', called_time = ?
            WHERE id = ?
        ''', (called_time, entry_id))
        
        conn.commit()
        conn.close()
        
        return QueueService.get_queue_entry(entry_id)
    
    @staticmethod
    def start_consultation(entry_id: int) -> Optional[QueueEntry]:
        """Start consultation for a patient"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        start_time = datetime.now()
        
        cursor.execute('''
            UPDATE opd_queue
            SET status = 'in_consultation', start_time = ?
            WHERE id = ?
        ''', (start_time, entry_id))
        
        conn.commit()
        conn.close()
        
        return QueueService.get_queue_entry(entry_id)
    
    @staticmethod
    def complete_consultation(entry_id: int, notes: str = None) -> Optional[QueueEntry]:
        """Complete consultation and update moving average"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get start time
        cursor.execute('''
            SELECT start_time, department, doctor_name FROM opd_queue WHERE id = ?
        ''', (entry_id,))
        
        result = cursor.fetchone()
        if not result or not result[0]:
            conn.close()
            return None
        
        start_time = datetime.fromisoformat(result[0])
        department = result[1]
        doctor_name = result[2]
        end_time = datetime.now()
        duration = int((end_time - start_time).total_seconds() / 60)
        
        cursor.execute('''
            UPDATE opd_queue
            SET status = 'completed', end_time = ?, consultation_duration = ?, notes = ?
            WHERE id = ?
        ''', (end_time, duration, notes, entry_id))
        
        conn.commit()
        conn.close()
        
        # Update moving average
        calculator = QueueService._get_wait_time_calculator()
        if calculator:
            calculator.add_consultation(department, duration, doctor_name)
        
        return QueueService.get_queue_entry(entry_id)
    
    @staticmethod
    def cancel_queue_entry(entry_id: int, reason: str = None) -> bool:
        """Cancel a queue entry"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE opd_queue
            SET status = 'cancelled', notes = ?
            WHERE id = ? AND status IN ('waiting', 'called')
        ''', (reason, entry_id))
        
        affected = cursor.rowcount
        conn.commit()
        conn.close()
        
        return affected > 0
    
    @staticmethod
    def get_queue_entry(entry_id: int) -> Optional[QueueEntry]:
        """Get a specific queue entry"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, token_number, patient_id, patient_name, department,
                   priority, status, check_in_time, called_time, start_time,
                   end_time, consultation_duration, doctor_name, notes
            FROM opd_queue WHERE id = ?
        ''', (entry_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return QueueEntry(
            id=row[0],
            token_number=row[1],
            patient_id=row[2],
            patient_name=row[3],
            department=row[4],
            priority=row[5],
            status=row[6],
            check_in_time=datetime.fromisoformat(row[7]) if row[7] else None,
            called_time=datetime.fromisoformat(row[8]) if row[8] else None,
            start_time=datetime.fromisoformat(row[9]) if row[9] else None,
            end_time=datetime.fromisoformat(row[10]) if row[10] else None,
            consultation_duration=row[11],
            doctor_name=row[12],
            notes=row[13]
        )
    
    @staticmethod
    def get_queue_statistics(department: str = None) -> List[QueueStatistics]:
        """Get queue statistics for department(s)"""
        from config import Config
        
        conn = get_db_connection()
        cursor = conn.cursor()
        today = datetime.now().date().isoformat()
        
        departments = [{'id': department, 'name': department}] if department else Config.OPD_DEPARTMENTS
        calculator = QueueService._get_wait_time_calculator()
        
        stats = []
        for dept in departments:
            dept_id = dept['id'] if isinstance(dept, dict) else dept
            dept_name = dept.get('name', dept_id) if isinstance(dept, dict) else dept_id
            
            # Count by status
            cursor.execute('''
                SELECT 
                    SUM(CASE WHEN status = 'waiting' THEN 1 ELSE 0 END) as waiting,
                    SUM(CASE WHEN status = 'in_consultation' THEN 1 ELSE 0 END) as in_consultation,
                    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                    MAX(CASE WHEN status IN ('called', 'in_consultation', 'completed') 
                        THEN token_number ELSE 0 END) as last_called,
                    MAX(token_number) as current_token,
                    AVG(CASE WHEN status = 'completed' THEN consultation_duration END) as avg_duration
                FROM opd_queue
                WHERE department = ? AND DATE(check_in_time) = ?
            ''', (dept_id, today))
            
            row = cursor.fetchone()
            
            waiting = row[0] or 0
            if calculator:
                avg_time = calculator.get_weighted_average_time(dept_id)
            else:
                # Use config default if calculator not available
                avg_time = next((d['avg_time'] for d in Config.OPD_DEPARTMENTS if d['id'] == dept_id), 10)
            
            estimated_wait = int(waiting * avg_time)
            
            stat = QueueStatistics(
                department=dept_id,
                department_name=dept_name,
                total_waiting=waiting,
                total_in_consultation=row[1] or 0,
                total_completed=row[2] or 0,
                avg_wait_time=round(row[5] or avg_time, 1),
                current_token=row[4] or 0,
                last_called_token=row[3] or 0,
                estimated_wait_time=estimated_wait
            )
            stats.append(stat)
        
        conn.close()
        return stats