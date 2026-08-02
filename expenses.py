from database import get_db_connection
from datetime import datetime

def add_expense(amount, reason, user_id):
    conn = get_db_connection()
    exp_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # تقريب المنصرف المدخل فورياً لخانين عشريتين
    conn.execute("INSERT INTO expenses (amount, reason, exp_date, user_id) VALUES (?, ?, ?, ?)", 
                 (round(float(amount), 2), reason, exp_date, user_id))
    conn.commit()
    conn.close()

def get_today_expenses():
    conn = get_db_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    result = conn.execute("SELECT SUM(amount) as total FROM expenses WHERE date(exp_date) = ?", (today,)).fetchone()
    conn.close()
    return result['total'] if result and result['total'] else 0

def get_all_expenses(start_date=None, end_date=None, reason_filter=None):
    conn = get_db_connection()
    query = """
        SELECT e.exp_id, e.amount, e.reason, e.exp_date, u.username 
        FROM expenses e
        LEFT JOIN users u ON e.user_id = u.user_id
        WHERE 1=1
    """
    params = []
    if start_date:
        query += " AND date(e.exp_date) >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date(e.exp_date) <= ?"
        params.append(end_date)
    if reason_filter:
        query += " AND e.reason LIKE ?"
        params.append(f"%{reason_filter}%")
        
    query += " ORDER BY e.exp_date DESC"
    results = conn.execute(query, params).fetchall()
    conn.close()
    return results