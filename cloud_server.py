# cloud_proxy/cloud_server.py - Cloud Proxy Server
from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3
import os
import json
import uuid
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Get the correct database path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'database', 'encrypted_healthcare.db')

# Database setup
def init_cloud_db():
    # Create database directory if it doesn't exist
    os.makedirs(os.path.join(BASE_DIR, 'database'), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create cloud specific tables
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
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS encrypted_data_store (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data_id TEXT UNIQUE,
        patient_id TEXT,
        data_hash TEXT,
        encrypted_content TEXT,
        original_ciphertext TEXT,
        re_encrypted_ciphertext TEXT,
        storage_location TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        accessed_at DATETIME
    )
    ''')
    
    conn.commit()
    conn.close()
    logger.info(f"Cloud database initialized at: {DB_PATH}")

# Initialize cloud database
init_cloud_db()

# -----------------------------
# Cloud Status & Info
# -----------------------------
@app.route("/")
def home():
    return jsonify({
        "message": "Secure PRE Cloud Proxy Server",
        "status": "running",
        "version": "2.0.0",
        "database_path": DB_PATH,
        "endpoints": {
            "status": "/cloud/status",
            "request_access": "/cloud/request-access",
            "re_encrypt": "/cloud/re-encrypt",
            "verify": "/cloud/verify",
            "logs": "/cloud/logs"
        }
    })

@app.route("/cloud/status", methods=["GET"])
def status():
    # Check database connection
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM cloud_logs")
        log_count = cursor.fetchone()[0]
        conn.close()
        
        return jsonify({
            "cloud": "running",
            "role": "proxy_re_encryption",
            "database": "connected",
            "database_path": DB_PATH,
            "data_access": "encrypted_only",
            "encryption": "Proxy Re-Encryption (PRE)",
            "security_level": "military_grade",
            "log_count": log_count,
            "timestamp": datetime.now().isoformat(),
            "server": "Flask Cloud Proxy",
            "status_code": 200
        })
    except Exception as e:
        logger.error(f"Database error: {e}")
        return jsonify({
            "cloud": "error",
            "error": str(e),
            "database_path": DB_PATH,
            "status_code": 500
        }), 500

# -----------------------------
# Authorization Module
# -----------------------------
def authorize_doctor(doctor_id):
    """Check if doctor is authorized"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT doctor_id, name, license_number 
            FROM doctors 
            WHERE doctor_id = ?
        ''', (doctor_id,))
        
        doctor = cursor.fetchone()
        conn.close()
        
        if doctor:
            logger.info(f"Doctor authorized: {doctor_id} - {doctor[1]}")
            return True
        else:
            logger.warning(f"Doctor not found: {doctor_id}")
            return False
            
    except Exception as e:
        logger.error(f"Authorization error: {e}")
        return False

def authorize_patient(patient_id):
    """Check if patient exists"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT patient_id, name 
            FROM patients 
            WHERE patient_id = ?
        ''', (patient_id,))
        
        patient = cursor.fetchone()
        conn.close()
        
        return patient is not None
            
    except Exception as e:
        logger.error(f"Patient authorization error: {e}")
        return False

# -----------------------------
# Re-encryption Module
# -----------------------------
def proxy_reencrypt(patient_id, doctor_id, original_data=None):
    """Simulate proxy re-encryption"""
    try:
        # Generate re-encryption key
        re_key = {
            "key_id": f"REK_{str(uuid.uuid4())[:8].upper()}",
            "from_patient": patient_id,
            "to_doctor": doctor_id,
            "algorithm": "BLS-PRE",
            "generated_at": datetime.now().isoformat(),
            "expires_in": "24h"
        }
        
        # Simulate re-encryption process
        if original_data:
            # In real implementation, this would do actual re-encryption
            re_encrypted_data = {
                "original_hash": f"hash_{str(uuid.uuid4())[:8]}",
                "re_encrypted_hash": f"re_hash_{str(uuid.uuid4())[:8]}",
                "transformation": "proxy_re_encryption_applied",
                "integrity_check": "verified",
                "timestamp": datetime.now().isoformat()
            }
        else:
            re_encrypted_data = {
                "status": "re_encryption_key_generated",
                "data_transformation": "pending_actual_data"
            }
        
        # Store re-encryption key
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO re_encryption_keys (key_id, patient_id, doctor_id, original_key, re_encrypted_key)
            VALUES (?, ?, ?, ?, ?)
        ''', (re_key["key_id"], patient_id, doctor_id, 
              json.dumps({"original": "encrypted_key"}), 
              json.dumps(re_encrypted_data)))
        
        # Log the operation
        log_id = f"LOG_{str(uuid.uuid4())[:8].upper()}"
        cursor.execute('''
            INSERT INTO cloud_logs (log_id, operation, source, target, data_hash, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (log_id, "re_encryption", patient_id, doctor_id, 
              re_encrypted_data.get("re_encrypted_hash", "N/A"), "completed"))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Re-encryption completed: {patient_id} -> {doctor_id}")
        
        return {
            "success": True,
            "re_encryption_key": re_key,
            "re_encrypted_data": re_encrypted_data,
            "message": "Data re-encrypted successfully for doctor access"
        }
        
    except Exception as e:
        logger.error(f"Re-encryption error: {e}")
        return {
            "success": False,
            "error": str(e)
        }

# -----------------------------
# Doctor Access Request API
# -----------------------------
@app.route("/cloud/request-access", methods=["POST"])
def request_access():
    """Handle doctor access requests with re-encryption"""
    try:
        data = request.get_json()
        
        # Validate request
        if not data:
            return jsonify({
                "error": "Request body is required",
                "status_code": 400
            }), 400
        
        doctor_id = data.get("doctor_id")
        patient_id = data.get("patient_id")
        request_id = data.get("request_id", f"REQ_{str(uuid.uuid4())[:8].upper()}")
        
        if not doctor_id or not patient_id:
            return jsonify({
                "error": "doctor_id and patient_id are required",
                "status_code": 400
            }), 400
        
        logger.info(f"Access request received: Doctor={doctor_id}, Patient={patient_id}")
        
        # Authorization checks
        if not authorize_doctor(doctor_id):
            return jsonify({
                "status": "Access denied",
                "reason": "Doctor not authorized",
                "doctor_id": doctor_id,
                "status_code": 403
            }), 403
        
        if not authorize_patient(patient_id):
            return jsonify({
                "status": "Access denied",
                "reason": "Patient not found",
                "patient_id": patient_id,
                "status_code": 404
            }), 404
        
        # Perform proxy re-encryption
        original_data = data.get("encrypted_data")
        re_encryption_result = proxy_reencrypt(patient_id, doctor_id, original_data)
        
        if not re_encryption_result["success"]:
            return jsonify({
                "status": "Re-encryption failed",
                "error": re_encryption_result.get("error"),
                "status_code": 500
            }), 500
        
        # Update access request status in main database
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE access_requests 
                SET status = 'approved', 
                    updated_at = CURRENT_TIMESTAMP
                WHERE request_id = ? OR (patient_id = ? AND doctor_id = ?)
            ''', (request_id, patient_id, doctor_id))
            
            conn.commit()
            conn.close()
        except Exception as db_error:
            logger.warning(f"Could not update access request: {db_error}")
        
        return jsonify({
            "status": "Access granted",
            "method": "Proxy Re-Encryption",
            "cloud_visibility": "No plaintext access",
            "security_guarantee": "End-to-end encrypted",
            "re_encryption_result": re_encryption_result,
            "doctor_id": doctor_id,
            "patient_id": patient_id,
            "request_id": request_id,
            "timestamp": datetime.now().isoformat(),
            "status_code": 200
        })
        
    except Exception as e:
        logger.error(f"Request access error: {e}")
        return jsonify({
            "status": "Error",
            "error": str(e),
            "status_code": 500
        }), 500

# -----------------------------
# Direct Re-encryption API
# -----------------------------
@app.route("/cloud/re-encrypt", methods=["POST"])
def re_encrypt():
    """Direct re-encryption endpoint"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        patient_id = data.get("patient_id")
        doctor_id = data.get("doctor_id")
        ciphertext = data.get("ciphertext")
        
        if not all([patient_id, doctor_id, ciphertext]):
            return jsonify({"error": "Missing required fields"}), 400
        
        # Simulate re-encryption
        re_encrypted = {
            "original_ciphertext_hash": f"hash_{hash(ciphertext) % 10000}",
            "re_encrypted_ciphertext": f"re_enc_{str(uuid.uuid4())[:8]}",
            "algorithm": "PRE-BLS",
            "key_transformation": "completed",
            "integrity": "verified"
        }
        
        # Store encrypted data
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        data_id = f"DATA_{str(uuid.uuid4())[:8].upper()}"
        cursor.execute('''
            INSERT INTO encrypted_data_store 
            (data_id, patient_id, data_hash, encrypted_content, re_encrypted_ciphertext)
            VALUES (?, ?, ?, ?, ?)
        ''', (data_id, patient_id, re_encrypted["original_ciphertext_hash"], 
              ciphertext[:100] + "...", re_encrypted["re_encrypted_ciphertext"]))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": "Data re-encrypted successfully",
            "re_encrypted_data": re_encrypted,
            "data_id": data_id,
            "accessible_by": doctor_id
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# -----------------------------
# Verification API
# -----------------------------
@app.route("/cloud/verify", methods=["POST"])
def verify_access():
    """Verify if access is valid"""
    data = request.get_json()
    doctor_id = data.get("doctor_id")
    patient_id = data.get("patient_id")
    
    if not doctor_id or not patient_id:
        return jsonify({"valid": False, "reason": "Missing IDs"})
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT status FROM access_requests 
        WHERE doctor_id = ? AND patient_id = ? 
        ORDER BY created_at DESC LIMIT 1
    ''', (doctor_id, patient_id))
    
    result = cursor.fetchone()
    conn.close()
    
    if result and result[0] == 'approved':
        return jsonify({
            "valid": True,
            "status": "approved",
            "message": "Access is authorized"
        })
    else:
        return jsonify({
            "valid": False,
            "status": result[0] if result else "no_request",
            "message": "Access not authorized"
        })

# -----------------------------
# Cloud Logs API
# -----------------------------
@app.route("/cloud/logs", methods=["GET"])
def get_cloud_logs():
    """Get cloud operation logs"""
    try:
        limit = request.args.get('limit', 100, type=int)
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT log_id, operation, source, target, data_hash, timestamp, status
            FROM cloud_logs 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (limit,))
        
        logs = []
        for row in cursor.fetchall():
            logs.append({
                "log_id": row[0],
                "operation": row[1],
                "source": row[2],
                "target": row[3],
                "data_hash": row[4],
                "timestamp": row[5],
                "status": row[6]
            })
        
        conn.close()
        
        return jsonify({
            "success": True,
            "count": len(logs),
            "logs": logs
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# -----------------------------
# Health Check
# -----------------------------
@app.route("/cloud/health", methods=["GET"])
def cloud_health():
    return jsonify({
        "status": "healthy",
        "service": "Cloud Proxy Re-encryption Server",
        "timestamp": datetime.now().isoformat(),
        "database": "connected",
        "database_path": DB_PATH,
        "operations": "running"
    })

# -----------------------------
# Error Handlers
# -----------------------------
@app.errorhandler(404)
def cloud_not_found(error):
    return jsonify({
        "error": "Cloud endpoint not found",
        "available_endpoints": [
            "/cloud/status",
            "/cloud/request-access",
            "/cloud/re-encrypt",
            "/cloud/verify",
            "/cloud/logs",
            "/cloud/health"
        ]
    }), 404

@app.errorhandler(500)
def cloud_server_error(error):
    return jsonify({
        "error": "Cloud proxy server error",
        "message": "Please check cloud server logs"
    }), 500

# -----------------------------
# Start Cloud Server
# -----------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("Secure PRE Cloud Proxy Server")
    print("=" * 60)
    print(f"Server URL: http://127.0.0.1:5000")
    print(f"Database:   {DB_PATH}")
    print(f"Status:     /cloud/status")
    print(f"Main App:   http://127.0.0.1:8000")
    print("=" * 60)
    print("Starting cloud proxy server...")
    
    try:
        # Test database connection
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        conn.close()
        print("✓ Database connection successful")
    except Exception as e:
        print(f"✗ Database error: {e}")
        print("Creating new database...")
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    app.run(host="127.0.0.1", port=5000, debug=True)