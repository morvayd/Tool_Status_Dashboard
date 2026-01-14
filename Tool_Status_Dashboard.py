"""
MFG Tool Dashboard Application
Displays manufacturing tool status from CSV data with SQLite persistence
"""

import os
import sqlite3
import csv
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from pathlib import Path

app = Flask(__name__)

# Configuration
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / 'mfg_tools.db'
DEFAULT_CSV = BASE_DIR / 'sample_data.csv'

def init_database():
    """Initialize SQLite database with tools table"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tools (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mfg_tool_name TEXT NOT NULL,
            current_status TEXT NOT NULL,
            next_action TEXT NOT NULL,
            responsible_party TEXT NOT NULL,
            eta TEXT NOT NULL,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

def load_csv_to_db(csv_path):
    """Load CSV data into SQLite database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Clear existing data
    cursor.execute('DELETE FROM tools')
    
    # Read CSV and insert data
    with open(csv_path, 'r', encoding='utf-8') as file:
        csv_reader = csv.DictReader(file)
        for row in csv_reader:
            cursor.execute('''
                INSERT INTO tools (mfg_tool_name, current_status, next_action, 
                                   responsible_party, eta)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                row['MFGToolName'],
                row['CurrentStatus'],
                row['NextAction'],
                row['ResponsibleParty'],
                row['ETA']
            ))
    
    conn.commit()
    conn.close()

def get_all_tools():
    """Retrieve all tools from database"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, mfg_tool_name, current_status, next_action, 
               responsible_party, eta, last_updated
        FROM tools
        ORDER BY id
    ''')
    
    tools = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return tools

@app.route('/')
def index():
    """Main dashboard page"""
    tools = get_all_tools()
    return render_template('index.html', tools=tools)

@app.route('/api/tools', methods=['GET'])
def get_tools():
    """API endpoint to get all tools"""
    tools = get_all_tools()
    return jsonify(tools)

@app.route('/api/reload', methods=['POST'])
def reload_data():
    """API endpoint to reload data from CSV"""
    try:
        data = request.get_json()
        csv_path = data.get('csv_path', str(DEFAULT_CSV))
        
        # Check if file exists
        if not os.path.exists(csv_path):
            return jsonify({
                'success': False,
                'message': f'CSV file not found: {csv_path}'
            }), 404
        
        # Load CSV into database
        load_csv_to_db(csv_path)
        
        # Get updated tools
        tools = get_all_tools()
        
        return jsonify({
            'success': True,
            'message': f'Successfully loaded {len(tools)} tools from CSV',
            'tools': tools
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error loading CSV: {str(e)}'
        }), 500

@app.route('/api/upload', methods=['POST'])
def upload_csv():
    """API endpoint to upload and process a new CSV file"""
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': 'No file provided'
            }), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': 'No file selected'
            }), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({
                'success': False,
                'message': 'File must be a CSV'
            }), 400
        
        # Save uploaded file temporarily
        temp_path = BASE_DIR / 'temp_upload.csv'
        file.save(temp_path)
        
        # Load into database
        load_csv_to_db(temp_path)
        
        # Get updated tools
        tools = get_all_tools()
        
        # Clean up temp file
        os.remove(temp_path)
        
        return jsonify({
            'success': True,
            'message': f'Successfully loaded {len(tools)} tools from uploaded CSV',
            'tools': tools
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error processing upload: {str(e)}'
        }), 500

def initialize_app():
    """Initialize the application"""
    # Create database
    init_database()
    
    # Load default CSV if database is empty
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM tools')
    count = cursor.fetchone()[0]
    conn.close()
    
    if count == 0 and DEFAULT_CSV.exists():
        print(f"Loading default data from {DEFAULT_CSV}")
        load_csv_to_db(DEFAULT_CSV)

if __name__ == '__main__':
    initialize_app()
    print("=" * 60)
    print("MFG Tool Dashboard Application")
    print("=" * 60)
    print(f"Database: {DB_PATH}")
    print(f"Default CSV: {DEFAULT_CSV}")
    print("Starting server on http://127.0.0.1:5000")
    print("=" * 60)
    app.run(debug=True, host='127.0.0.1', port=5000)