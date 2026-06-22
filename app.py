from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
CORS(app) # Allows frontend to communicate with backend

# Database Configuration
db_config = {
    'host': 'localhost',
    'user': 'root',       # Change to your MySQL username
    'password': '1234',   # Change to your MySQL password
    'database': 'university_exam_db'
}

def get_db_connection():
    try:
        conn = mysql.connector.connect(**db_config)
        return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

# ==========================================
# AUTHENTICATION (RBAC)
# ==========================================
@app.route('/login', methods=['POST'])
def login():
    data = request.json
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        query = "SELECT user_id, username, role FROM users WHERE username = %s AND password = %s"
        cursor.execute(query, (data.get('username'), data.get('password')))
        user = cursor.fetchone()
        
        if user:
            return jsonify({"status": "success", "user": user})
        else:
            return jsonify({"error": "Invalid credentials"}), 401
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ==========================================
# STUDENT CRUD OPERATIONS
# ==========================================
@app.route('/students', methods=['GET', 'POST'])
def handle_students():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        if request.method == 'GET':
            # Built-in NOW() demonstrated in schema, CONCAT used here
            cursor.execute("SELECT student_id, CONCAT(name, ' (', dept, ')') as full_info, name, dept, email FROM students")
            return jsonify({"status": "success", "data": cursor.fetchall()})
            
        elif request.method == 'POST':
            data = request.json
            query = "INSERT INTO students (student_id, name, dept, email) VALUES (%s, %s, %s, %s)"
            cursor.execute(query, (data['student_id'], data['name'], data['dept'], data['email']))
            conn.commit()
            return jsonify({"status": "success", "message": "Student added"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/students/<id>', methods=['PUT', 'DELETE'])
def update_delete_student(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        if request.method == 'PUT':
            data = request.json
            query = "UPDATE students SET name=%s, dept=%s, email=%s WHERE student_id=%s"
            cursor.execute(query, (data['name'], data['dept'], data['email'], id))
            conn.commit()
            return jsonify({"status": "success", "message": "Student updated"})
            
        elif request.method == 'DELETE':
            cursor.execute("DELETE FROM students WHERE student_id=%s", (id,))
            conn.commit()
            return jsonify({"status": "success", "message": "Student deleted"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ==========================================
# MARKS ENTRY
# ==========================================
@app.route('/marks', methods=['POST'])
def add_marks():
    data = request.json
    conn = get_db_connection()
    
    # Safety check: Did the database disconnect?
    if not conn:
        print("CRITICAL ERROR: No database connection.")
        return jsonify({"error": "Database connection failed"}), 500
        
    try:
        cursor = conn.cursor()
        query = """
            INSERT INTO marks (student_id, subject_id, marks) 
            VALUES (%s, %s, %s) 
            ON DUPLICATE KEY UPDATE marks = %s
        """
        cursor.execute(query, (data['student_id'], data['subject_id'], data['marks'], data['marks']))
        conn.commit()
        return jsonify({"status": "success", "message": "Marks recorded successfully"})
    except Exception as e:
        # MAGIC BULLET: This will print the EXACT error to your terminal!
        print(f"\n--- ERROR IN /marks ROUTE ---\n{str(e)}\n-----------------------------\n")
        return jsonify({"error": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if conn:
            conn.close()

# ==========================================
# RESULTS & AGGREGATIONS (JOIN & Built-in Functions)
# ==========================================
@app.route('/results', methods=['GET'])
def get_results():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Complex JOIN query with automatic grade calculation via BETWEEN
        query = """
            SELECT s.student_id, s.name, sub.subject_name, m.marks, g.grade
            FROM students s
            JOIN marks m ON s.student_id = m.student_id
            JOIN subjects sub ON m.subject_id = sub.subject_id
            JOIN grades g ON m.marks BETWEEN g.min_marks AND g.max_marks
        """
        cursor.execute(query)
        results = cursor.fetchall()
        
        # Aggregate Functions (AVG, MAX, COUNT, ROUND)
        stats_query = """
            SELECT 
                COUNT(DISTINCT student_id) as total_students_graded,
                ROUND(AVG(marks), 2) as average_marks,
                MAX(marks) as highest_mark
            FROM marks
        """
        cursor.execute(stats_query)
        stats = cursor.fetchone()
        
        return jsonify({
            "status": "success", 
            "data": results,
            "stats": stats
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

# ==========================================
# SUBJECT CRUD OPERATIONS
# ==========================================
@app.route('/subjects', methods=['GET', 'POST'])
def handle_subjects():
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
        
    cursor = conn.cursor(dictionary=True)
    
    try:
        if request.method == 'GET':
            cursor.execute("SELECT subject_id, subject_name, credits FROM subjects")
            return jsonify({"status": "success", "data": cursor.fetchall()})
            
        elif request.method == 'POST':
            data = request.json
            query = "INSERT INTO subjects (subject_id, subject_name, credits) VALUES (%s, %s, %s)"
            cursor.execute(query, (data['subject_id'], data['subject_name'], data['credits']))
            conn.commit()
            return jsonify({"status": "success", "message": "Subject added successfully"})
    except Exception as e:
        print(f"\n--- ERROR IN /subjects ROUTE ---\n{str(e)}\n-----------------------------\n")
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    app.run(debug=True, port=5000)