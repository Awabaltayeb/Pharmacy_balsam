import hashlib
import os
from database import get_db_connection

def hash_password(password, salt=None):
    if salt is None: salt = os.urandom(16).hex()
    pwd_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return pwd_hash, salt

def create_user(username, password, role="pharmacist"):
    if not username or not password: return False
    conn = get_db_connection()
    try:
        if conn.execute("SELECT user_id FROM users WHERE username = ?", (username,)).fetchone(): return False
        pwd_hash, salt = hash_password(password)
        conn.execute("INSERT INTO users (username, password_hash, salt, role) VALUES (?, ?, ?, ?)", (username, pwd_hash, salt, role))
        conn.commit(); return True
    finally: conn.close()

def login_user(username, password):
    conn = get_db_connection()
    user = conn.execute("SELECT user_id, password_hash, salt, role FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    if user and hash_password(password, user['salt'])[0] == user['password_hash']:
        return user['user_id'], user['role']
    return None

def get_all_users():
    conn = get_db_connection()
    users = conn.execute("SELECT user_id, username, role FROM users").fetchall()
    conn.close(); return users

def delete_user(user_id):
    conn = get_db_connection()
    if user_id == 1: conn.close(); return False
    conn.execute("DELETE FROM users WHERE user_id=?", (user_id,))
    conn.commit(); conn.close(); return True

def update_password(user_id, new_password):
    if not new_password: return False
    pwd_hash, salt = hash_password(new_password)
    conn = get_db_connection()
    conn.execute("UPDATE users SET password_hash=?, salt=? WHERE user_id=?", (pwd_hash, salt, user_id))
    conn.commit(); conn.close(); return True

def seed_admin():
    conn = get_db_connection()
    exists = conn.execute("SELECT user_id FROM users WHERE role='admin' LIMIT 1").fetchone()
    conn.close()
    if not exists:
        create_user("admin", "Admin@1234", "admin")
        return True
    return False

def has_any_admin():
    conn = get_db_connection()
    row = conn.execute("SELECT COUNT(*) as count FROM users WHERE role='admin'").fetchone()
    conn.close()
    return row['count'] > 0