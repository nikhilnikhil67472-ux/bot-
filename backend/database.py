import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'leads.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT NOT NULL,
            message_template TEXT NOT NULL,
            status TEXT DEFAULT 'running',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messaged_leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id INTEGER,
            username TEXT NOT NULL,
            full_name TEXT,
            messaged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(campaign_id) REFERENCES campaigns(id),
            UNIQUE(username)
        )
    ''')
    conn.commit()
    conn.close()

def is_messaged(username: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM messaged_leads WHERE username = ?", (username,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def record_message(campaign_id: int, username: str, full_name: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO messaged_leads (campaign_id, username, full_name)
            VALUES (?, ?, ?)
        ''', (campaign_id, username, full_name))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    finally:
        conn.close()

init_db()
