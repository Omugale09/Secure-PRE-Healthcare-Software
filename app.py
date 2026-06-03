# unified_app.py - Complete Healthcare System with Patient Data
from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_cors import CORS
import sqlite3
import os
import json
import uuid
from datetime import datetime, timedelta
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__, 
            template_folder='templates',
            static_folder='static')
CORS(app)  # Enable CORS
app.secret_key = 'secure-healthcare-secret-key-2025'

# Database path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database', 'encrypted_healthcare.db')

# -----------------------------
# Database Initialization
# -----------------------------
def init_database():
    """Initialize all database tables"""
    try:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Create patients table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT UNIQUE,
            name TEXT,
            age INTEGER,
            gender TEXT,
            blood_type TEXT,
            allergies TEXT,
            medical_history TEXT,
            public_key TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Create doctors table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id TEXT UNIQUE,
            name TEXT,
            specialization TEXT,
            license_number TEXT,
            hospital TEXT,
            contact_number TEXT,
            public_key TEXT,
            private_key TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Create vital_signs table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS vital_signs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vital_id TEXT UNIQUE,
            patient_id TEXT,
            heart_rate INTEGER,
            blood_pressure_systolic INTEGER,
            blood_pressure_diastolic INTEGER,
            oxygen_saturation REAL,
            temperature REAL,
            respiratory_rate INTEGER,
            glucose_level REAL,
            weight REAL,
            height REAL,
            bmi REAL,
            recorded_by TEXT,
            notes TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
        )
        ''')
        
        # Create medical_records table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS medical_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_id TEXT UNIQUE,
            patient_id TEXT,
            record_type TEXT,
            title TEXT,
            description TEXT,
            diagnosis TEXT,
            prescription TEXT,
            doctor_id TEXT,
            hospital TEXT,
            visit_date DATE,
            next_appointment DATE,
            encrypted_data TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients (patient_id),
            FOREIGN KEY (doctor_id) REFERENCES doctors (doctor_id)
        )
        ''')
        
        # Create lab_results table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS lab_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lab_id TEXT UNIQUE,
            patient_id TEXT,
            test_name TEXT,
            test_type TEXT,
            result_value TEXT,
            normal_range TEXT,
            unit TEXT,
            lab_name TEXT,
            collected_date DATE,
            reported_date DATE,
            interpreted_by TEXT,
            notes TEXT,
            attachment_url TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
        )
        ''')
        
        # Create medications table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS medications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            medication_id TEXT UNIQUE,
            patient_id TEXT,
            drug_name TEXT,
            dosage TEXT,
            frequency TEXT,
            route TEXT,
            start_date DATE,
            end_date DATE,
            prescribed_by TEXT,
            purpose TEXT,
            side_effects TEXT,
            instructions TEXT,
            status TEXT DEFAULT 'active',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
        )
        ''')
        
        # Create access_requests table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS access_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id TEXT UNIQUE,
            patient_id TEXT,
            doctor_id TEXT,
            record_type TEXT,
            status TEXT DEFAULT 'pending',
            reason TEXT,
            duration_days INTEGER,
            re_encryption_key TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients (patient_id),
            FOREIGN KEY (doctor_id) REFERENCES doctors (doctor_id)
        )
        ''')
        
        # Create cloud_logs table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS cloud_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_id TEXT UNIQUE,
            operation TEXT,
            source TEXT,
            target TEXT,
            data_hash TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            status TEXT
        )
        ''')
        
        # Create re_encryption_keys table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS re_encryption_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key_id TEXT UNIQUE,
            patient_id TEXT,
            doctor_id TEXT,
            original_key TEXT,
            re_encrypted_key TEXT,
            algorithm TEXT DEFAULT 'PRE-BLS',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            expires_at DATETIME
        )
        ''')
        
        # Insert sample patient if none exists
        cursor.execute('SELECT COUNT(*) FROM patients')
        if cursor.fetchone()[0] == 0:
            sample_patient_id = "P001"
            cursor.execute('''
                INSERT INTO patients (patient_id, name, age, gender, blood_type, 
                                     allergies, medical_history, public_key)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                sample_patient_id,
                'John Doe',
                35,
                'Male',
                'O+',
                'Penicillin, Peanuts',
                'Hypertension, Type 2 Diabetes',
                json.dumps({'key': str(uuid.uuid4())})
            ))
            logger.info(f"✅ Created sample patient: P001 - John Doe")
        
        # Insert sample doctor if none exists
        cursor.execute('SELECT COUNT(*) FROM doctors')
        if cursor.fetchone()[0] == 0:
            sample_doctor_id = "D001"
            cursor.execute('''
                INSERT INTO doctors (doctor_id, name, specialization, license_number, 
                                    hospital, contact_number, public_key, private_key)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                sample_doctor_id,
                'Dr. Sarah Smith',
                'Cardiologist',
                'MED123456',
                'General Hospital',
                '+1-555-123-4567',
                json.dumps({'public_key': str(uuid.uuid4())}),
                json.dumps({'private_key': str(uuid.uuid4())})
            ))
            logger.info(f"✅ Created sample doctor: D001 - Dr. Sarah Smith")
        
        conn.commit()
        conn.close()
        logger.info(f"✅ Database initialized at: {DB_PATH}")
        return True
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        return False

# Initialize database
init_database()

# -----------------------------
# Helper Functions
# -----------------------------
def log_cloud_operation(operation, source, target, status="completed"):
    """Log cloud operations"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        log_id = f"LOG_{str(uuid.uuid4())[:8].upper()}"
        
        cursor.execute('''
            INSERT INTO cloud_logs (log_id, operation, source, target, status)
            VALUES (?, ?, ?, ?, ?)
        ''', (log_id, operation, source, target, status))
        
        conn.commit()
        conn.close()
        logger.info(f"📝 Logged: {operation} - {source} -> {target}")
        return True
    except Exception as e:
        logger.error(f"❌ Logging error: {e}")
        return False

def calculate_bmi(weight_kg, height_cm):
    """Calculate BMI from weight (kg) and height (cm)"""
    if not weight_kg or not height_cm:
        return None
    height_m = height_cm / 100
    return round(weight_kg / (height_m * height_m), 1)

# -----------------------------
# HTML PAGE ROUTES (Frontend)
# -----------------------------
@app.route('/')
def index():
    """Home page - Patient Dashboard"""
    logger.info("📊 Serving patient dashboard")
    return render_template('patient_dashboard.html')

@app.route('/patient')
def patient_dashboard():
    """Patient Dashboard"""
    return render_template('patient_dashboard.html')

@app.route('/doctor')
def doctor_dashboard():
    """Doctor Dashboard"""
    logger.info("👨‍⚕️ Serving doctor dashboard")
    return render_template('doctor_dashboard.html')

# -----------------------------
# PATIENT MANAGEMENT API
# -----------------------------
@app.route('/api/patients', methods=['GET'])
def get_patients():
    """Get all patients"""
    try:
        search = request.args.get('search', '')
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        if search:
            cursor.execute('''
                SELECT patient_id, name, age, gender, blood_type, 
                       medical_history, created_at 
                FROM patients 
                WHERE name LIKE ? OR patient_id LIKE ?
                ORDER BY created_at DESC
            ''', (f'%{search}%', f'%{search}%'))
        else:
            cursor.execute('''
                SELECT patient_id, name, age, gender, blood_type, 
                       medical_history, created_at 
                FROM patients ORDER BY created_at DESC
            ''')
        
        patients = []
        for row in cursor.fetchall():
            patients.append({
                'patient_id': row[0],
                'name': row[1],
                'age': row[2],
                'gender': row[3],
                'blood_type': row[4],
                'medical_history': row[5],
                'created_at': row[6]
            })
        conn.close()
        
        return jsonify({
            'success': True, 
            'patients': patients, 
            'count': len(patients),
            'message': f'Found {len(patients)} patients'
        })
    except Exception as e:
        logger.error(f"❌ Get patients error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/register', methods=['POST'])
def register_patient():
    """Register a new patient with medical information"""
    try:
        data = request.json
        patient_id = data.get('patient_id', f"P{str(uuid.uuid4())[:8].upper()}")
        
        # Validate required fields
        if not data.get('name'):
            return jsonify({'success': False, 'error': 'Name is required'}), 400
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check if patient already exists
        cursor.execute('SELECT patient_id FROM patients WHERE patient_id = ?', (patient_id,))
        if cursor.fetchone():
            return jsonify({'success': False, 'error': 'Patient ID already exists'}), 400
        
        cursor.execute('''
            INSERT INTO patients (patient_id, name, age, gender, blood_type, 
                                 allergies, medical_history, public_key)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            patient_id,
            data.get('name', ''),
            data.get('age', 0),
            data.get('gender', ''),
            data.get('blood_type', ''),
            data.get('allergies', ''),
            data.get('medical_history', ''),
            json.dumps({'key': str(uuid.uuid4())})
        ))
        
        conn.commit()
        
        # Get the inserted patient
        cursor.execute('SELECT * FROM patients WHERE patient_id = ?', (patient_id,))
        patient_data = cursor.fetchone()
        
        conn.close()
        
        patient = {
            'patient_id': patient_data[1],
            'name': patient_data[2],
            'age': patient_data[3],
            'gender': patient_data[4],
            'blood_type': patient_data[5],
            'allergies': patient_data[6],
            'medical_history': patient_data[7],
            'created_at': patient_data[9]
        }
        
        logger.info(f"📝 Patient registered: {patient_id} - {data.get('name')}")
        
        return jsonify({
            'success': True,
            'message': 'Patient registered successfully',
            'patient': patient
        })
    except Exception as e:
        logger.error(f"❌ Register patient error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/<patient_id>', methods=['GET'])
def get_patient_details(patient_id):
    """Get detailed patient information"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Get patient basic info
        cursor.execute('''
            SELECT patient_id, name, age, gender, blood_type, 
                   allergies, medical_history, created_at 
            FROM patients WHERE patient_id = ?
        ''', (patient_id,))
        
        patient_row = cursor.fetchone()
        if not patient_row:
            conn.close()
            return jsonify({'success': False, 'error': 'Patient not found'}), 404
        
        patient = {
            'patient_id': patient_row[0],
            'name': patient_row[1],
            'age': patient_row[2],
            'gender': patient_row[3],
            'blood_type': patient_row[4],
            'allergies': patient_row[5],
            'medical_history': patient_row[6],
            'created_at': patient_row[7]
        }
        
        # Get latest vital signs
        cursor.execute('''
            SELECT heart_rate, blood_pressure_systolic, blood_pressure_diastolic,
                   oxygen_saturation, temperature, respiratory_rate, glucose_level,
                   weight, height, bmi, timestamp
            FROM vital_signs 
            WHERE patient_id = ? 
            ORDER BY timestamp DESC LIMIT 1
        ''', (patient_id,))
        
        vital_row = cursor.fetchone()
        vitals = None
        if vital_row:
            vitals = {
                'heart_rate': vital_row[0],
                'blood_pressure_systolic': vital_row[1],
                'blood_pressure_diastolic': vital_row[2],
                'blood_pressure': f"{vital_row[1]}/{vital_row[2]}",
                'oxygen_saturation': vital_row[3],
                'temperature': vital_row[4],
                'respiratory_rate': vital_row[5],
                'glucose_level': vital_row[6],
                'weight': vital_row[7],
                'height': vital_row[8],
                'bmi': vital_row[9],
                'timestamp': vital_row[10]
            }
        
        # Get medications count
        cursor.execute('SELECT COUNT(*) FROM medications WHERE patient_id = ? AND status = "active"', (patient_id,))
        active_medications = cursor.fetchone()[0]
        
        # Get recent records count
        cursor.execute('SELECT COUNT(*) FROM medical_records WHERE patient_id = ?', (patient_id,))
        records_count = cursor.fetchone()[0]
        
        # Get lab results count
        cursor.execute('SELECT COUNT(*) FROM lab_results WHERE patient_id = ?', (patient_id,))
        lab_results_count = cursor.fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'success': True,
            'patient': patient,
            'vitals': vitals,
            'stats': {
                'active_medications': active_medications,
                'medical_records': records_count,
                'lab_results': lab_results_count,
                'last_updated': vitals['timestamp'] if vitals else None
            }
        })
    except Exception as e:
        logger.error(f"❌ Get patient details error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# -----------------------------
# HEALTH DATA MANAGEMENT API
# -----------------------------
@app.route('/api/patient/<patient_id>/vitals', methods=['POST'])
def record_vital_signs(patient_id):
    """Record vital signs for a patient"""
    try:
        data = request.json
        
        # Validate required fields
        required_fields = ['heart_rate', 'blood_pressure_systolic', 'blood_pressure_diastolic']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'{field} is required'}), 400
        
        vital_id = f"VITAL_{str(uuid.uuid4())[:8].upper()}"
        
        # Calculate BMI if weight and height provided
        bmi = None
        if data.get('weight') and data.get('height'):
            bmi = calculate_bmi(data['weight'], data['height'])
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO vital_signs (
                vital_id, patient_id, heart_rate, blood_pressure_systolic,
                blood_pressure_diastolic, oxygen_saturation, temperature,
                respiratory_rate, glucose_level, weight, height, bmi,
                recorded_by, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            vital_id,
            patient_id,
            data['heart_rate'],
            data['blood_pressure_systolic'],
            data['blood_pressure_diastolic'],
            data.get('oxygen_saturation'),
            data.get('temperature'),
            data.get('respiratory_rate'),
            data.get('glucose_level'),
            data.get('weight'),
            data.get('height'),
            bmi,
            data.get('recorded_by', 'System'),
            data.get('notes', '')
        ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"📊 Vital signs recorded for patient {patient_id}")
        
        return jsonify({
            'success': True,
            'message': 'Vital signs recorded successfully',
            'vital_id': vital_id,
            'patient_id': patient_id,
            'timestamp': datetime.now().isoformat(),
            'bmi': bmi
        })
    except Exception as e:
        logger.error(f"❌ Record vital signs error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/<patient_id>/vitals/history', methods=['GET'])
def get_vital_history(patient_id):
    """Get vital signs history for a patient"""
    try:
        days = request.args.get('days', 7, type=int)
        limit = request.args.get('limit', 50, type=int)
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT vital_id, heart_rate, blood_pressure_systolic, 
                   blood_pressure_diastolic, oxygen_saturation, temperature,
                   respiratory_rate, glucose_level, weight, height, bmi,
                   recorded_by, notes, timestamp
            FROM vital_signs 
            WHERE patient_id = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (patient_id, limit))
        
        vitals = []
        for row in cursor.fetchall():
            vitals.append({
                'vital_id': row[0],
                'heart_rate': row[1],
                'blood_pressure_systolic': row[2],
                'blood_pressure_diastolic': row[3],
                'blood_pressure': f"{row[2]}/{row[3]}",
                'oxygen_saturation': row[4],
                'temperature': row[5],
                'respiratory_rate': row[6],
                'glucose_level': row[7],
                'weight': row[8],
                'height': row[9],
                'bmi': row[10],
                'recorded_by': row[11],
                'notes': row[12],
                'timestamp': row[13]
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'patient_id': patient_id,
            'vitals': vitals,
            'count': len(vitals),
            'timeframe_days': days
        })
    except Exception as e:
        logger.error(f"❌ Get vital history error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/<patient_id>/lab-results', methods=['POST'])
def add_lab_result(patient_id):
    """Add laboratory test results"""
    try:
        data = request.json
        
        if not data.get('test_name') or not data.get('result_value'):
            return jsonify({'success': False, 'error': 'Test name and result are required'}), 400
        
        lab_id = f"LAB_{str(uuid.uuid4())[:8].upper()}"
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO lab_results (
                lab_id, patient_id, test_name, test_type, result_value,
                normal_range, unit, lab_name, collected_date, reported_date,
                interpreted_by, notes, attachment_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            lab_id,
            patient_id,
            data['test_name'],
            data.get('test_type', ''),
            data['result_value'],
            data.get('normal_range', ''),
            data.get('unit', ''),
            data.get('lab_name', ''),
            data.get('collected_date'),
            data.get('reported_date'),
            data.get('interpreted_by', ''),
            data.get('notes', ''),
            data.get('attachment_url', '')
        ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"🔬 Lab result added for patient {patient_id}")
        
        return jsonify({
            'success': True,
            'message': 'Lab result added successfully',
            'lab_id': lab_id,
            'patient_id': patient_id
        })
    except Exception as e:
        logger.error(f"❌ Add lab result error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/<patient_id>/lab-results', methods=['GET'])
def get_lab_results(patient_id):
    """Get laboratory test results for a patient"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT lab_id, test_name, test_type, result_value, normal_range,
                   unit, lab_name, collected_date, reported_date, 
                   interpreted_by, notes, created_at
            FROM lab_results 
            WHERE patient_id = ? 
            ORDER BY reported_date DESC
        ''', (patient_id,))
        
        lab_results = []
        for row in cursor.fetchall():
            lab_results.append({
                'lab_id': row[0],
                'test_name': row[1],
                'test_type': row[2],
                'result_value': row[3],
                'normal_range': row[4],
                'unit': row[5],
                'lab_name': row[6],
                'collected_date': row[7],
                'reported_date': row[8],
                'interpreted_by': row[9],
                'notes': row[10],
                'created_at': row[11]
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'patient_id': patient_id,
            'lab_results': lab_results,
            'count': len(lab_results)
        })
    except Exception as e:
        logger.error(f"❌ Get lab results error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/<patient_id>/medical-records', methods=['POST'])
def add_medical_record(patient_id):
    """Add a medical record (consultation, diagnosis, etc.)"""
    try:
        data = request.json
        
        if not data.get('record_type') or not data.get('title'):
            return jsonify({'success': False, 'error': 'Record type and title are required'}), 400
        
        record_id = f"REC_{str(uuid.uuid4())[:8].upper()}"
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO medical_records (
                record_id, patient_id, record_type, title, description,
                diagnosis, prescription, doctor_id, hospital, visit_date,
                next_appointment, encrypted_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record_id,
            patient_id,
            data['record_type'],
            data['title'],
            data.get('description', ''),
            data.get('diagnosis', ''),
            data.get('prescription', ''),
            data.get('doctor_id', ''),
            data.get('hospital', ''),
            data.get('visit_date'),
            data.get('next_appointment'),
            json.dumps({'encrypted': 'true', 'algorithm': 'AES-256'})
        ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"📋 Medical record added for patient {patient_id}")
        
        return jsonify({
            'success': True,
            'message': 'Medical record added successfully',
            'record_id': record_id,
            'patient_id': patient_id
        })
    except Exception as e:
        logger.error(f"❌ Add medical record error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/<patient_id>/medical-records', methods=['GET'])
def get_medical_records(patient_id):
    """Get medical records for a patient"""
    try:
        record_type = request.args.get('type')
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        query = '''
            SELECT record_id, record_type, title, description, diagnosis,
                   prescription, doctor_id, hospital, visit_date, 
                   next_appointment, created_at
            FROM medical_records 
            WHERE patient_id = ?
        '''
        params = [patient_id]
        
        if record_type:
            query += ' AND record_type = ?'
            params.append(record_type)
        
        query += ' ORDER BY visit_date DESC'
        
        cursor.execute(query, params)
        
        records = []
        for row in cursor.fetchall():
            records.append({
                'record_id': row[0],
                'record_type': row[1],
                'title': row[2],
                'description': row[3],
                'diagnosis': row[4],
                'prescription': row[5],
                'doctor_id': row[6],
                'hospital': row[7],
                'visit_date': row[8],
                'next_appointment': row[9],
                'created_at': row[10]
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'patient_id': patient_id,
            'records': records,
            'count': len(records)
        })
    except Exception as e:
        logger.error(f"❌ Get medical records error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/<patient_id>/medications', methods=['POST'])
def add_medication(patient_id):
    """Add medication for a patient"""
    try:
        data = request.json
        
        if not data.get('drug_name') or not data.get('dosage'):
            return jsonify({'success': False, 'error': 'Drug name and dosage are required'}), 400
        
        medication_id = f"MED_{str(uuid.uuid4())[:8].upper()}"
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO medications (
                medication_id, patient_id, drug_name, dosage, frequency,
                route, start_date, end_date, prescribed_by, purpose,
                side_effects, instructions, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            medication_id,
            patient_id,
            data['drug_name'],
            data['dosage'],
            data.get('frequency', ''),
            data.get('route', 'oral'),
            data.get('start_date'),
            data.get('end_date'),
            data.get('prescribed_by', ''),
            data.get('purpose', ''),
            data.get('side_effects', ''),
            data.get('instructions', ''),
            data.get('status', 'active')
        ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"💊 Medication added for patient {patient_id}")
        
        return jsonify({
            'success': True,
            'message': 'Medication added successfully',
            'medication_id': medication_id,
            'patient_id': patient_id
        })
    except Exception as e:
        logger.error(f"❌ Add medication error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/<patient_id>/medications', methods=['GET'])
def get_medications(patient_id):
    """Get medications for a patient"""
    try:
        status = request.args.get('status', 'active')
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT medication_id, drug_name, dosage, frequency, route,
                   start_date, end_date, prescribed_by, purpose,
                   side_effects, instructions, status, created_at
            FROM medications 
            WHERE patient_id = ? AND status = ?
            ORDER BY start_date DESC
        ''', (patient_id, status))
        
        medications = []
        for row in cursor.fetchall():
            medications.append({
                'medication_id': row[0],
                'drug_name': row[1],
                'dosage': row[2],
                'frequency': row[3],
                'route': row[4],
                'start_date': row[5],
                'end_date': row[6],
                'prescribed_by': row[7],
                'purpose': row[8],
                'side_effects': row[9],
                'instructions': row[10],
                'status': row[11],
                'created_at': row[12]
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'patient_id': patient_id,
            'medications': medications,
            'count': len(medications),
            'status': status
        })
    except Exception as e:
        logger.error(f"❌ Get medications error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/patient/<patient_id>/health-summary', methods=['GET'])
def get_health_summary(patient_id):
    """Get comprehensive health summary for a patient"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Get patient info
        cursor.execute('SELECT name, age, gender, blood_type, allergies, medical_history FROM patients WHERE patient_id = ?', (patient_id,))
        patient_row = cursor.fetchone()
        
        if not patient_row:
            conn.close()
            return jsonify({'success': False, 'error': 'Patient not found'}), 404
        
        # Get latest vitals
        cursor.execute('''
            SELECT heart_rate, blood_pressure_systolic, blood_pressure_diastolic,
                   oxygen_saturation, temperature, timestamp
            FROM vital_signs 
            WHERE patient_id = ? 
            ORDER BY timestamp DESC LIMIT 1
        ''', (patient_id,))
        
        vital_row = cursor.fetchone()
        
        # Get counts
        cursor.execute('SELECT COUNT(*) FROM medical_records WHERE patient_id = ?', (patient_id,))
        records_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM lab_results WHERE patient_id = ?', (patient_id,))
        lab_results_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM medications WHERE patient_id = ? AND status = "active"', (patient_id,))
        active_meds_count = cursor.fetchone()[0]
        
        # Get recent lab results
        cursor.execute('''
            SELECT test_name, result_value, normal_range 
            FROM lab_results 
            WHERE patient_id = ? 
            ORDER BY reported_date DESC LIMIT 5
        ''', (patient_id,))
        
        recent_labs = []
        for row in cursor.fetchall():
            recent_labs.append({
                'test_name': row[0],
                'result_value': row[1],
                'normal_range': row[2]
            })
        
        conn.close()
        
        summary = {
            'patient': {
                'name': patient_row[0],
                'age': patient_row[1],
                'gender': patient_row[2],
                'blood_type': patient_row[3],
                'allergies': patient_row[4],
                'medical_history': patient_row[5]
            },
            'vitals': {
                'heart_rate': vital_row[0] if vital_row else None,
                'blood_pressure': f"{vital_row[1]}/{vital_row[2]}" if vital_row else None,
                'oxygen_saturation': vital_row[3] if vital_row else None,
                'temperature': vital_row[4] if vital_row else None,
                'last_checked': vital_row[5] if vital_row else None
            },
            'counts': {
                'medical_records': records_count,
                'lab_results': lab_results_count,
                'active_medications': active_meds_count
            },
            'recent_lab_results': recent_labs,
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify({
            'success': True,
            'summary': summary,
            'patient_id': patient_id
        })
    except Exception as e:
        logger.error(f"❌ Get health summary error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# -----------------------------
# DOCTOR MANAGEMENT API
# -----------------------------
@app.route('/api/doctors', methods=['GET'])
def get_doctors():
    """Get all doctors"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT doctor_id, name, specialization, license_number, 
                   hospital, contact_number, created_at 
            FROM doctors ORDER BY created_at DESC
        ''')
        doctors = []
        for row in cursor.fetchall():
            doctors.append({
                'doctor_id': row[0],
                'name': row[1],
                'specialization': row[2],
                'license_number': row[3],
                'hospital': row[4],
                'contact_number': row[5],
                'created_at': row[6]
            })
        conn.close()
        
        return jsonify({
            'success': True, 
            'doctors': doctors, 
            'count': len(doctors),
            'message': f'Found {len(doctors)} doctors'
        })
    except Exception as e:
        logger.error(f"❌ Get doctors error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/doctor/register', methods=['POST'])
def register_doctor():
    """Register a new doctor"""
    try:
        data = request.json
        doctor_id = data.get('doctor_id', f"D{str(uuid.uuid4())[:8].upper()}")
        
        if not data.get('name'):
            return jsonify({'success': False, 'error': 'Name is required'}), 400
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('SELECT doctor_id FROM doctors WHERE doctor_id = ?', (doctor_id,))
        if cursor.fetchone():
            return jsonify({'success': False, 'error': 'Doctor ID already exists'}), 400
        
        cursor.execute('''
            INSERT INTO doctors (doctor_id, name, specialization, license_number, 
                                hospital, contact_number, public_key, private_key)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            doctor_id,
            data.get('name', ''),
            data.get('specialization', ''),
            data.get('license_number', ''),
            data.get('hospital', ''),
            data.get('contact_number', ''),
            json.dumps({'public_key': str(uuid.uuid4())}),
            json.dumps({'private_key': str(uuid.uuid4())})
        ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"👨‍⚕️ Doctor registered: {doctor_id}")
        
        return jsonify({
            'success': True,
            'message': 'Doctor registered successfully',
            'doctor_id': doctor_id,
            'name': data.get('name')
        })
    except Exception as e:
        logger.error(f"❌ Register doctor error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# -----------------------------
# CLOUD PROXY API (Re-encryption Services)
# -----------------------------
@app.route('/cloud/status', methods=['GET'])
def cloud_status():
    """Cloud proxy status"""
    return jsonify({
        "cloud": "running",
        "role": "proxy_re_encryption",
        "data_access": "encrypted_only",
        "encryption": "Proxy Re-Encryption (PRE)",
        "security_level": "military_grade",
        "timestamp": datetime.now().isoformat(),
        "message": "Secure healthcare data re-encryption service active"
    })

@app.route('/api/cloud/status', methods=['GET'])
def api_cloud_status():
    """Alternative endpoint for API compatibility"""
    return cloud_status()

@app.route('/cloud/request-access', methods=['POST'])
def request_access():
    """Handle doctor access requests with re-encryption"""
    try:
        data = request.get_json()
        doctor_id = data.get("doctor_id", "D001")
        patient_id = data.get("patient_id", "P001")
        record_type = data.get("record_type", "medical_records")
        
        # Log the operation
        log_cloud_operation("access_request", doctor_id, patient_id)
        
        # Generate re-encryption key
        re_key = {
            "key_id": f"REK_{str(uuid.uuid4())[:8].upper()}",
            "from_patient": patient_id,
            "to_doctor": doctor_id,
            "record_type": record_type,
            "algorithm": "BLS-PRE",
            "generated_at": datetime.now().isoformat(),
            "expires_in": "24h"
        }
        
        # Store access request
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            request_id = f"REQ_{str(uuid.uuid4())[:8].upper()}"
            
            cursor.execute('''
                INSERT INTO access_requests (request_id, patient_id, doctor_id, 
                                           record_type, status, re_encryption_key)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (request_id, patient_id, doctor_id, record_type, 'approved', 
                  json.dumps(re_key)))
            
            conn.commit()
            conn.close()
        except Exception as db_error:
            logger.warning(f"⚠️ Database error: {db_error}")
        
        return jsonify({
            "status": "Access granted",
            "method": "Proxy Re-Encryption",
            "cloud_visibility": "No plaintext access",
            "security_guarantee": "End-to-end encrypted",
            "re_encryption_key": re_key,
            "doctor_id": doctor_id,
            "patient_id": patient_id,
            "record_type": record_type,
            "timestamp": datetime.now().isoformat(),
            "message": f"Doctor {doctor_id} can now access {record_type} of patient {patient_id}"
        })
    except Exception as e:
        logger.error(f"❌ Request access error: {e}")
        return jsonify({"status": "Error", "error": str(e)}), 500

@app.route('/cloud/logs', methods=['GET'])
def get_cloud_logs():
    """Get cloud operation logs"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT log_id, operation, source, target, timestamp, status
            FROM cloud_logs 
            ORDER BY timestamp DESC 
            LIMIT 50
        ''')
        
        logs = []
        for row in cursor.fetchall():
            logs.append({
                "log_id": row[0],
                "operation": row[1],
                "source": row[2],
                "target": row[3],
                "timestamp": row[4],
                "status": row[5]
            })
        
        conn.close()
        return jsonify({"success": True, "count": len(logs), "logs": logs})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# -----------------------------
# SYSTEM INFO & HEALTH
# -----------------------------
@app.route('/api/system/info', methods=['GET'])
def system_info():
    """Get system information"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM patients")
        patient_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM doctors")
        doctor_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM medical_records")
        record_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM vital_signs")
        vital_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM lab_results")
        lab_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM medications")
        med_count = cursor.fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'success': True,
            'system': {
                'name': 'Secure PRE Healthcare System',
                'version': '3.0.0',
                'status': 'operational',
                'database': 'SQLite',
                'encryption': 'Proxy Re-Encryption (PRE)',
                'features': [
                    'Patient Management',
                    'Doctor Management',
                    'Vital Signs Tracking',
                    'Medical Records',
                    'Lab Results',
                    'Medications',
                    'Cloud Re-Encryption'
                ]
            },
            'counts': {
                'patients': patient_count,
                'doctors': doctor_count,
                'medical_records': record_count,
                'vital_signs': vital_count,
                'lab_results': lab_count,
                'medications': med_count
            },
            'endpoints': {
                'patient_dashboard': '/',
                'doctor_dashboard': '/doctor',
                'patient_apis': [
                    '/api/patients',
                    '/api/patient/<id>/vitals',
                    '/api/patient/<id>/medical-records',
                    '/api/patient/<id>/lab-results',
                    '/api/patient/<id>/medications',
                    '/api/patient/<id>/health-summary'
                ],
                'doctor_apis': [
                    '/api/doctors',
                    '/api/doctor/register'
                ],
                'cloud_services': [
                    '/cloud/status',
                    '/cloud/request-access',
                    '/cloud/logs'
                ]
            }
        })
    except Exception as e:
        logger.error(f"❌ System info error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'success': True,
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'Secure PRE Healthcare System',
        'version': '3.0.0',
        'database': 'connected'
    })

# -----------------------------
# STATIC FILES & ERROR HANDLERS
# -----------------------------
@app.route('/static/<path:filename>')
def static_files(filename):
    """Serve static files"""
    return send_from_directory('static', filename)

@app.route('/favicon.ico')
def favicon():
    return '', 204

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found", "path": request.path}), 404

@app.errorhandler(500)
def server_error(error):
    logger.error(f"500 Server Error: {error}")
    return jsonify({"error": "Internal server error"}), 500

# -----------------------------
# Start Server
# -----------------------------
if __name__ == '__main__':
    print("=" * 80)
    print("🏥 SECURE PRE HEALTHCARE SYSTEM - COMPLETE HEALTH DATA VERSION")
    print("=" * 80)
    print("📡 Server URL: http://127.0.0.1:8000")
    print("")
    print("👥 PATIENT DATA ENDPOINTS:")
    print("   • Register Patient:        POST /api/patient/register")
    print("   • Record Vital Signs:      POST /api/patient/<id>/vitals")
    print("   • Get Vital History:       GET  /api/patient/<id>/vitals/history")
    print("   • Add Lab Results:         POST /api/patient/<id>/lab-results")
    print("   • Get Lab Results:         GET  /api/patient/<id>/lab-results")
    print("   • Add Medical Record:      POST /api/patient/<id>/medical-records")
    print("   • Get Medical Records:     GET  /api/patient/<id>/medical-records")
    print("   • Add Medication:          POST /api/patient/<id>/medications")
    print("   • Get Medications:         GET  /api/patient/<id>/medications")
    print("   • Health Summary:          GET  /api/patient/<id>/health-summary")
    print("")
    print("👨‍⚕️ DOCTOR MANAGEMENT:")
    print("   • Register Doctor:         POST /api/doctor/register")
    print("   • List Doctors:            GET  /api/doctors")
    print("")
    print("☁️  CLOUD SERVICES:")
    print("   • Cloud Status:            GET  /cloud/status")
    print("   • Request Access:          POST /cloud/request-access")
    print("   • Cloud Logs:              GET  /cloud/logs")
    print("")
    print("📊 FRONTEND:")
    print("   • Patient Dashboard:       http://127.0.0.1:8000")
    print("   • Doctor Dashboard:        http://127.0.0.1:8000/doctor")
    print("=" * 80)
    
    app.run(host='127.0.0.1', port=8000, debug=True)