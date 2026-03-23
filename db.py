# db.py  ─ MySQL connection helper
# Install: pip install mysql-connector-python

import mysql.connector

DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "your_password",   # ← change this
    "database": "sales_management_system"
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

def run_query(sql, params=None, fetch=True):
    """Execute a query and optionally return rows."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params or ())
    if fetch:
        result = cursor.fetchall()
    else:
        conn.commit()
        result = cursor.rowcount
    cursor.close()
    conn.close()
    return result

def run_insert(sql, params=None):
    """Execute INSERT/UPDATE and return last inserted id."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(sql, params or ())
    conn.commit()
    last_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return last_id
