"""
Bed Management Service
Handles bed availability and allocation
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional
from database import get_db_connection
from models import Bed, BedSummary
from config import Config

class BedService:
    """Service for managing hospital beds"""
    
    @staticmethod
    def get_all_beds() -> List[Bed]:
        """Get all beds with their current status"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT b.id, b.bed_number, b.bed_type, b.ward_name, b.floor,
                   b.status, b.patient_id, p.name as patient_name,
                   b.admission_date, b.expected_discharge, b.notes
            FROM beds b
            LEFT JOIN patients p ON b.patient_id = p.id
            ORDER BY b.bed_type, b.bed_number
        ''')
        
        beds = []
        for row in cursor.fetchall():
            bed = Bed(
                id=row[0],
                bed_number=row[1],
                bed_type=row[2],
                ward_name=row[3],
                floor=row[4],
                status=row[5],
                patient_id=row[6],
                patient_name=row[7],
                admission_date=datetime.fromisoformat(row[8]) if row[8] else None,
                expected_discharge=datetime.fromisoformat(row[9]) if row[9] else None,
                notes=row[10]
            )
            beds.append(bed)
        
        conn.close()
        return beds
    
    @staticmethod
    def get_beds_by_type(bed_type: str) -> List[Bed]:
        """Get beds of a specific type"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT b.id, b.bed_number, b.bed_type, b.ward_name, b.floor,
                   b.status, b.patient_id, p.name as patient_name,
                   b.admission_date, b.expected_discharge, b.notes
            FROM beds b
            LEFT JOIN patients p ON b.patient_id = p.id
            WHERE b.bed_type = ?
            ORDER BY b.bed_number
        ''', (bed_type,))
        
        beds = []
        for row in cursor.fetchall():
            bed = Bed(
                id=row[0],
                bed_number=row[1],
                bed_type=row[2],
                ward_name=row[3],
                floor=row[4],
                status=row[5],
                patient_id=row[6],
                patient_name=row[7],
                admission_date=datetime.fromisoformat(row[8]) if row[8] else None,
                expected_discharge=datetime.fromisoformat(row[9]) if row[9] else None,
                notes=row[10]
            )
            beds.append(bed)
        
        conn.close()
        return beds
    
    @staticmethod
    def get_bed_summary() -> List[BedSummary]:
        """Get summary of bed availability by type"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        summaries = []
        for bed_type, config in Config.BED_TYPES.items():
            cursor.execute('''
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'available' THEN 1 ELSE 0 END) as available,
                    SUM(CASE WHEN status = 'occupied' THEN 1 ELSE 0 END) as occupied,
                    SUM(CASE WHEN status = 'reserved' THEN 1 ELSE 0 END) as reserved,
                    SUM(CASE WHEN status = 'maintenance' THEN 1 ELSE 0 END) as maintenance
                FROM beds WHERE bed_type = ?
            ''', (bed_type,))
            
            row = cursor.fetchone()
            total = row[0] or 0
            occupied = row[2] or 0
            
            summary = BedSummary(
                bed_type=bed_type,
                ward_name=config['name'],
                total=total,
                available=row[1] or 0,
                occupied=occupied,
                reserved=row[3] or 0,
                maintenance=row[4] or 0,
                occupancy_rate=round((occupied / total * 100) if total > 0 else 0, 1)
            )
            summaries.append(summary)
        
        conn.close()
        return summaries
    
    @staticmethod
    def get_overall_summary() -> Dict:
        """Get overall bed summary across all types"""
        summaries = BedService.get_bed_summary()
        
        total = sum(s.total for s in summaries)
        available = sum(s.available for s in summaries)
        occupied = sum(s.occupied for s in summaries)
        reserved = sum(s.reserved for s in summaries)
        maintenance = sum(s.maintenance for s in summaries)
        
        return {
            'total': total,
            'available': available,
            'occupied': occupied,
            'reserved': reserved,
            'maintenance': maintenance,
            'occupancy_rate': round((occupied / total * 100) if total > 0 else 0, 1),
            'by_type': [s.to_dict() for s in summaries]
        }
    
    @staticmethod
    def allocate_bed(bed_id: int, patient_id: int, 
                     expected_days: int = 3, notes: str = None) -> Optional[Bed]:
        """Allocate a bed to a patient"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if bed is available
        cursor.execute('SELECT status FROM beds WHERE id = ?', (bed_id,))
        result = cursor.fetchone()
        
        if not result or result[0] != 'available':
            conn.close()
            return None
        
        admission_date = datetime.now()
        expected_discharge = admission_date + timedelta(days=expected_days)
        
        cursor.execute('''
            UPDATE beds
            SET status = 'occupied', patient_id = ?, 
                admission_date = ?, expected_discharge = ?, 
                notes = ?, updated_at = ?
            WHERE id = ?
        ''', (patient_id, admission_date, expected_discharge, 
              notes, datetime.now(), bed_id))
        
        conn.commit()
        conn.close()
        
        return BedService.get_bed(bed_id)
    
    @staticmethod
    def release_bed(bed_id: int, notes: str = None) -> Optional[Bed]:
        """Release a bed (patient discharge)"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE beds
            SET status = 'available', patient_id = NULL,
                admission_date = NULL, expected_discharge = NULL,
                notes = ?, updated_at = ?
            WHERE id = ?
        ''', (notes, datetime.now(), bed_id))
        
        conn.commit()
        conn.close()
        
        return BedService.get_bed(bed_id)
    
    @staticmethod
    def reserve_bed(bed_id: int, notes: str = None) -> Optional[Bed]:
        """Reserve a bed for upcoming admission"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT status FROM beds WHERE id = ?', (bed_id,))
        result = cursor.fetchone()
        
        if not result or result[0] != 'available':
            conn.close()
            return None
        
        cursor.execute('''
            UPDATE beds
            SET status = 'reserved', notes = ?, updated_at = ?
            WHERE id = ?
        ''', (notes, datetime.now(), bed_id))
        
        conn.commit()
        conn.close()
        
        return BedService.get_bed(bed_id)
    
    @staticmethod
    def set_maintenance(bed_id: int, notes: str = None) -> Optional[Bed]:
        """Set bed to maintenance status"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE beds
            SET status = 'maintenance', patient_id = NULL,
                admission_date = NULL, expected_discharge = NULL,
                notes = ?, updated_at = ?
            WHERE id = ?
        ''', (notes, datetime.now(), bed_id))
        
        conn.commit()
        conn.close()
        
        return BedService.get_bed(bed_id)
    
    @staticmethod
    def get_bed(bed_id: int) -> Optional[Bed]:
        """Get a specific bed"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT b.id, b.bed_number, b.bed_type, b.ward_name, b.floor,
                   b.status, b.patient_id, p.name as patient_name,
                   b.admission_date, b.expected_discharge, b.notes
            FROM beds b
            LEFT JOIN patients p ON b.patient_id = p.id
            WHERE b.id = ?
        ''', (bed_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return Bed(
            id=row[0],
            bed_number=row[1],
            bed_type=row[2],
            ward_name=row[3],
            floor=row[4],
            status=row[5],
            patient_id=row[6],
            patient_name=row[7],
            admission_date=datetime.fromisoformat(row[8]) if row[8] else None,
            expected_discharge=datetime.fromisoformat(row[9]) if row[9] else None,
            notes=row[10]
        )
    
    @staticmethod
    def get_available_beds(bed_type: str = None) -> List[Bed]:
        """Get all available beds, optionally filtered by type"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if bed_type:
            cursor.execute('''
                SELECT id, bed_number, bed_type, ward_name, floor, status
                FROM beds WHERE status = 'available' AND bed_type = ?
                ORDER BY bed_number
            ''', (bed_type,))
        else:
            cursor.execute('''
                SELECT id, bed_number, bed_type, ward_name, floor, status
                FROM beds WHERE status = 'available'
                ORDER BY bed_type, bed_number
            ''')
        
        beds = []
        for row in cursor.fetchall():
            bed = Bed(
                id=row[0],
                bed_number=row[1],
                bed_type=row[2],
                ward_name=row[3],
                floor=row[4],
                status=row[5]
            )
            beds.append(bed)
        
        conn.close()
        return beds
    
    @staticmethod
    def get_discharges_today() -> List[Bed]:
        """Get beds with expected discharge today"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        today = datetime.now().date().isoformat()
        
        cursor.execute('''
            SELECT b.id, b.bed_number, b.bed_type, b.ward_name, b.floor,
                   b.status, b.patient_id, p.name as patient_name,
                   b.admission_date, b.expected_discharge, b.notes
            FROM beds b
            LEFT JOIN patients p ON b.patient_id = p.id
            WHERE DATE(b.expected_discharge) = ? AND b.status = 'occupied'
            ORDER BY b.expected_discharge
        ''', (today,))
        
        beds = []
        for row in cursor.fetchall():
            bed = Bed(
                id=row[0],
                bed_number=row[1],
                bed_type=row[2],
                ward_name=row[3],
                floor=row[4],
                status=row[5],
                patient_id=row[6],
                patient_name=row[7],
                admission_date=datetime.fromisoformat(row[8]) if row[8] else None,
                expected_discharge=datetime.fromisoformat(row[9]) if row[9] else None,
                notes=row[10]
            )
            beds.append(bed)
        
        conn.close()
        return beds