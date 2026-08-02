from database import get_db_connection
from datetime import datetime, timedelta
import settings

def get_low_stock_drugs():
    threshold = int(settings.get_setting('low_stock') or 10)
    conn = get_db_connection()
    results = conn.execute("SELECT * FROM drugs WHERE quantity <= ? AND is_active=1 ORDER BY quantity", (threshold,)).fetchall()
    conn.close()
    return results

def get_expiring_drugs():
    days = int(settings.get_setting('expiry_days') or 30)
    target_date = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
    conn = get_db_connection()
    results = conn.execute("SELECT * FROM drugs WHERE expiry_date <= ? AND is_active=1 ORDER BY expiry_date", (target_date,)).fetchall()
    conn.close()
    return results

def get_license_alert():
    expiry_str = settings.get_setting('license_expiry') or ''
    if not expiry_str: return None
    try:
        days_left = (datetime.strptime(expiry_str, "%Y-%m-%d") - datetime.now()).days
        if days_left <= 60: return days_left
    except ValueError: pass
    return None