"""
Moving Average Algorithm for Wait Time Calculation
Uses the last 5 patient consultation times to predict wait times
"""

from collections import deque
from typing import Dict, List, Optional
import os
import sqlite3

class MovingAverageCalculator:
    """
    Calculates moving average of consultation times
    Adjusts in real-time based on actual completion speed of last 5 patients
    """
    
    def __init__(self, window_size: int = 5):
        """
        Initialize calculator with window size
        
        Args:
            window_size: Number of recent consultations to consider (default: 5)
        """
        self.window_size = window_size
        self._cache: Dict[str, deque] = {}
        # Only load initial data if database exists and table exists
        try:
            self._load_initial_data()
        except Exception as e:
            print(f"Note: Initial data not loaded - {e}")
            # Initialize empty cache for departments
            from config import Config
            for dept in Config.OPD_DEPARTMENTS:
                self._cache[dept['id']] = deque(maxlen=self.window_size)
    
    def _load_initial_data(self):
        """Load initial consultation history from database"""
        from database import get_db_connection
        
        # Check if database and table exist
        from config import Config
        if not os.path.exists(Config.DATABASE_PATH):
            print("Database does not exist yet, skipping initial data load")
            return
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if consultation_history table exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='consultation_history'
        """)
        
        if not cursor.fetchone():
            conn.close()
            print("Consultation history table does not exist yet")
            return
        
        cursor.execute('''
            SELECT DISTINCT department FROM consultation_history
        ''')
        departments = [row[0] for row in cursor.fetchall()]
        
        for dept in departments:
            cursor.execute('''
                SELECT duration FROM consultation_history
                WHERE department = ?
                ORDER BY recorded_at DESC
                LIMIT ?
            ''', (dept, self.window_size))
            
            durations = [row[0] for row in cursor.fetchall()]
            if durations:
                self._cache[dept] = deque(durations, maxlen=self.window_size)
        
        conn.close()
    
    def add_consultation(self, department: str, duration: int, doctor_name: str = None):
        """
        Add a new consultation duration to the moving average
        
        Args:
            department: Department ID
            duration: Consultation duration in minutes
            doctor_name: Optional doctor name
        """
        # Update cache
        if department not in self._cache:
            self._cache[department] = deque(maxlen=self.window_size)
        
        self._cache[department].append(duration)
        
        # Store in database if it exists
        try:
            from database import get_db_connection
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Check if table exists
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='consultation_history'
            """)
            
            if cursor.fetchone():
                cursor.execute('''
                    INSERT INTO consultation_history (department, doctor_name, duration)
                    VALUES (?, ?, ?)
                ''', (department, doctor_name, duration))
                conn.commit()
            
            conn.close()
        except Exception as e:
            print(f"Warning: Could not save consultation to database - {e}")
    
    def get_average_time(self, department: str) -> float:
        """
        Get the moving average consultation time for a department
        
        Args:
            department: Department ID
            
        Returns:
            Average consultation time in minutes
        """
        if department not in self._cache or len(self._cache[department]) == 0:
            # Return default from config if no data
            from config import Config
            for dept in Config.OPD_DEPARTMENTS:
                if dept['id'] == department:
                    return float(dept['avg_time'])
            return 10.0  # Default fallback
        
        return sum(self._cache[department]) / len(self._cache[department])
    
    def get_weighted_average_time(self, department: str) -> float:
        """
        Get weighted moving average (recent consultations have more weight)
        
        Args:
            department: Department ID
            
        Returns:
            Weighted average consultation time in minutes
        """
        if department not in self._cache or len(self._cache[department]) == 0:
            return self.get_average_time(department)
        
        values = list(self._cache[department])
        n = len(values)
        
        # Weights: most recent has highest weight
        weights = list(range(1, n + 1))
        weighted_sum = sum(v * w for v, w in zip(values, weights))
        total_weight = sum(weights)
        
        return weighted_sum / total_weight
    
    def estimate_wait_time(self, department: str, position: int) -> int:
        """
        Estimate wait time based on position in queue
        
        Args:
            department: Department ID
            position: Position in queue (1-based)
            
        Returns:
            Estimated wait time in minutes
        """
        avg_time = self.get_weighted_average_time(department)
        
        # Adjust based on position (earlier positions might be faster)
        if position <= 3:
            factor = 1.0
        elif position <= 6:
            factor = 1.1
        else:
            factor = 1.2
        
        return int(avg_time * (position - 1) * factor)
    
    def get_department_statistics(self, department: str) -> Dict:
        """
        Get detailed statistics for a department
        
        Args:
            department: Department ID
            
        Returns:
            Dictionary with statistics
        """
        if department not in self._cache or len(self._cache[department]) == 0:
            avg = self.get_average_time(department)
            return {
                'department': department,
                'sample_size': 0,
                'average_time': avg,
                'weighted_average': avg,
                'min_time': avg,
                'max_time': avg,
                'recent_times': []
            }
        
        values = list(self._cache[department])
        return {
            'department': department,
            'sample_size': len(values),
            'average_time': round(sum(values) / len(values), 1),
            'weighted_average': round(self.get_weighted_average_time(department), 1),
            'min_time': min(values),
            'max_time': max(values),
            'recent_times': values
        }
    
    def get_all_departments_statistics(self) -> List[Dict]:
        """Get statistics for all departments"""
        return [self.get_department_statistics(dept) for dept in self._cache.keys()]


# Create global instance - will be initialized when module is imported
wait_time_calculator = None

def initialize_calculator():
    """Initialize the calculator - called after database is ready"""
    global wait_time_calculator
    wait_time_calculator = MovingAverageCalculator()
    return wait_time_calculator

# Try to initialize, but don't fail if database doesn't exist yet
try:
    wait_time_calculator = MovingAverageCalculator()
except Exception as e:
    print(f"MovingAverageCalculator will be initialized after database setup")
    # Create a basic instance without database
    wait_time_calculator = None