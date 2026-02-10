"""
Waiting Time Service
Advanced calculations for patient wait times
"""

from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from database import get_db_connection
from config import Config

class WaitingTimeService:
    """Service for calculating and predicting waiting times"""
    
    @staticmethod
    def _get_wait_time_calculator():
        """Get wait time calculator instance"""
        from utils.moving_average import wait_time_calculator, initialize_calculator
        if wait_time_calculator is None:
            return initialize_calculator()
        return wait_time_calculator
    
    @staticmethod
    def get_current_wait_time(department: str) -> Dict:
        """
        Get current estimated wait time for a new patient
        
        Returns dict with:
        - estimated_minutes: Estimated wait time in minutes
        - queue_length: Number of patients waiting
        - avg_consultation_time: Average consultation time
        - confidence: Confidence level of estimate
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        today = datetime.now().date().isoformat()
        
        # Get waiting count
        cursor.execute('''
            SELECT COUNT(*) FROM opd_queue
            WHERE department = ? AND DATE(check_in_time) = ? AND status = 'waiting'
        ''', (department, today))
        
        queue_length = cursor.fetchone()[0]
        
        # Get current consultation
        cursor.execute('''
            SELECT start_time FROM opd_queue
            WHERE department = ? AND DATE(check_in_time) = ? AND status = 'in_consultation'
            ORDER BY start_time DESC LIMIT 1
        ''', (department, today))
        
        current_consultation = cursor.fetchone()
        remaining_current = 0
        
        calculator = WaitingTimeService._get_wait_time_calculator()
        
        if calculator:
            avg_time = calculator.get_weighted_average_time(department)
            stats = calculator.get_department_statistics(department)
        else:
            # Use config defaults if calculator not available
            avg_time = next((d['avg_time'] for d in Config.OPD_DEPARTMENTS if d['id'] == department), 10)
            stats = {'sample_size': 0}
        
        if current_consultation and current_consultation[0]:
            start = datetime.fromisoformat(current_consultation[0])
            elapsed = (datetime.now() - start).total_seconds() / 60
            remaining_current = max(0, avg_time - elapsed)
        
        conn.close()
        
        # Confidence based on sample size
        sample_size = stats.get('sample_size', 0)
        if sample_size >= 5:
            confidence = "high"
        elif sample_size >= 3:
            confidence = "medium"
        else:
            confidence = "low"
        
        estimated_minutes = int(remaining_current + (queue_length * avg_time))
        
        return {
            'department': department,
            'estimated_minutes': estimated_minutes,
            'estimated_time_formatted': WaitingTimeService.format_time(estimated_minutes),
            'queue_length': queue_length,
            'avg_consultation_time': round(avg_time, 1),
            'confidence': confidence,
            'current_in_consultation': current_consultation is not None,
            'remaining_current_consultation': round(remaining_current, 1)
        }
    
    @staticmethod
    def get_patient_wait_time(entry_id: int) -> Dict:
        """Get wait time estimate for a specific patient in queue"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get patient's queue entry
        cursor.execute('''
            SELECT department, status, check_in_time, token_number
            FROM opd_queue WHERE id = ?
        ''', (entry_id,))
        
        result = cursor.fetchone()
        if not result:
            conn.close()
            return {'error': 'Patient not found'}
        
        department, status, check_in_time, token_number = result
        
        if status != 'waiting':
            conn.close()
            return {
                'entry_id': entry_id,
                'status': status,
                'estimated_minutes': 0,
                'message': f'Patient is {status}'
            }
        
        # Get position in queue
        today = datetime.now().date().isoformat()
        cursor.execute('''
            SELECT COUNT(*) FROM opd_queue
            WHERE department = ? 
            AND DATE(check_in_time) = ?
            AND status = 'waiting'
            AND (
                (priority = 'emergency' AND 
                 (SELECT priority FROM opd_queue WHERE id = ?) != 'emergency')
                OR
                (priority = 'high' AND 
                 (SELECT priority FROM opd_queue WHERE id = ?) NOT IN ('emergency', 'high'))
                OR
                (check_in_time < ? AND 
                 priority = (SELECT priority FROM opd_queue WHERE id = ?))
            )
        ''', (department, today, entry_id, entry_id, check_in_time, entry_id))
        
        position = cursor.fetchone()[0] + 1
        conn.close()
        
        calculator = WaitingTimeService._get_wait_time_calculator()
        if calculator:
            estimated = calculator.estimate_wait_time(department, position)
        else:
            # Use simple calculation if calculator not available
            avg_time = next((d['avg_time'] for d in Config.OPD_DEPARTMENTS if d['id'] == department), 10)
            estimated = position * avg_time
            
        waited = int((datetime.now() - datetime.fromisoformat(check_in_time)).total_seconds() / 60)
        
        return {
            'entry_id': entry_id,
            'token_number': token_number,
            'department': department,
            'status': status,
            'position': position,
            'estimated_minutes': estimated,
            'estimated_time_formatted': WaitingTimeService.format_time(estimated),
            'waited_minutes': waited,
            'waited_time_formatted': WaitingTimeService.format_time(waited)
        }
    
    @staticmethod
    def get_all_departments_wait_time() -> List[Dict]:
        """Get wait times for all departments"""
        result = []
        for dept in Config.OPD_DEPARTMENTS:
            wait_info = WaitingTimeService.get_current_wait_time(dept['id'])
            wait_info['department_name'] = dept['name']
            result.append(wait_info)
        
        return result
    
    @staticmethod
    def get_peak_hours_analysis(department: str = None) -> Dict:
        """Analyze peak hours based on historical data"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = '''
            SELECT 
                strftime('%H', check_in_time) as hour,
                COUNT(*) as patient_count,
                AVG(consultation_duration) as avg_duration
            FROM opd_queue
            WHERE status = 'completed'
        '''
        
        if department:
            query += f" AND department = '{department}'"
        
        query += '''
            GROUP BY hour
            ORDER BY hour
        '''
        
        cursor.execute(query)
        
        hourly_data = {}
        for row in cursor.fetchall():
            if row[0]:  # Check if hour is not None
                hourly_data[int(row[0])] = {
                    'patient_count': row[1],
                    'avg_duration': round(row[2] or 0, 1)
                }
        
        conn.close()
        
        # Find peak hours
        if hourly_data:
            max_count = max(h['patient_count'] for h in hourly_data.values())
            peak_hours = [h for h, data in hourly_data.items() 
                         if data['patient_count'] >= max_count * 0.8]
        else:
            peak_hours = [10, 11, 15, 16]  # Default peak hours
        
        return {
            'hourly_distribution': hourly_data,
            'peak_hours': peak_hours,
            'recommended_visit_hours': [h for h in range(9, 17) if h not in peak_hours]
        }
    
    @staticmethod
    def format_time(minutes: int) -> str:
        """Format minutes into readable string"""
        if minutes < 1:
            return "Less than a minute"
        elif minutes < 60:
            return f"{minutes} min"
        else:
            hours = minutes // 60
            mins = minutes % 60
            if mins == 0:
                return f"{hours} hr"
            return f"{hours} hr {mins} min"
    
    @staticmethod
    def get_moving_average_stats() -> Dict:
        """Get moving average statistics for all departments"""
        calculator = WaitingTimeService._get_wait_time_calculator()
        
        if calculator:
            return {
                'window_size': Config.MOVING_AVERAGE_WINDOW,
                'departments': calculator.get_all_departments_statistics()
            }
        else:
            # Return empty statistics if calculator not available
            return {
                'window_size': Config.MOVING_AVERAGE_WINDOW,
                'departments': []
            }