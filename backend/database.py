"""
VoteSphere Database Module
SQLite database initialization and helper functions
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'database', 'votesphere.db')
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), '..', 'database', 'schema.sql')


def get_db_path():
    return os.path.abspath(DB_PATH)


def get_connection():
    """Return a database connection with row factory"""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize the database from schema.sql"""
    db_path = get_db_path()
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
    print(f"[DB] Database initialized at {db_path}")


def execute_query(query, params=(), fetchone=False, fetchall=False, commit=False):
    """Execute a SQL query with optional fetch/commit"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, params)
        if commit:
            conn.commit()
            return cursor.lastrowid
        if fetchone:
            return cursor.fetchone()
        if fetchall:
            return cursor.fetchall()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


# ----------------- Stats helpers -----------------

def get_voter_count():
    row = execute_query("SELECT COUNT(*) as c FROM users WHERE role='user'", fetchone=True)
    return row['c'] if row else 0


def get_votes_cast():
    row = execute_query("SELECT COUNT(*) as c FROM votes", fetchone=True)
    return row['c'] if row else 0


def get_candidate_results():
    return execute_query("""
        SELECT c.id, c.name, c.party, c.symbol, c.vote_count
        FROM candidates c
        ORDER BY c.vote_count DESC
    """, fetchall=True)


def get_fraud_alerts():
    return execute_query("""
        SELECT * FROM fraud_logs
        WHERE status = 'fraud_detected'
        ORDER BY timestamp DESC LIMIT 50
    """, fetchall=True)


def get_all_users():
    return execute_query("""
        SELECT id, name, email, voter_id, aadhaar, role, has_voted, created_at
        FROM users ORDER BY created_at DESC
    """, fetchall=True)
