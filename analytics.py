from database import get_db_connection
from datetime import datetime, timedelta
import expenses 

def get_financial_summary():
    conn = get_db_connection()
    cursor = conn.cursor()
    today = datetime.now().strftime("%Y-%m-%d")
    current_month = datetime.now().strftime("%Y-%m")
    
    cursor.execute("SELECT SUM(total_amount) as sales_today, SUM(profit) as profit_today, COUNT(DISTINCT invoice_ref) as invoice_count FROM sales WHERE date(sale_date) = ?", (today,))
    today_stats = cursor.fetchone()
    
    cursor.execute("SELECT SUM(profit) as profit_month FROM sales WHERE strftime('%Y-%m', sale_date) = ?", (current_month,))
    month_stats = cursor.fetchone()
    
    cursor.execute("SELECT SUM(total_amount - paid_amount) AS total_debt FROM debts")
    debt_row = cursor.fetchone()
    
    conn.close()
    
    exp_today = expenses.get_today_expenses()
    raw_profit_today = today_stats['profit_today'] or 0
    net_profit_today = raw_profit_today - exp_today
    
    return {
        "sales_today": today_stats['sales_today'] or 0,
        "profit_today": raw_profit_today,
        "expenses_today": exp_today,
        "net_profit_today": net_profit_today,
        "invoices_today": today_stats['invoice_count'] or 0,
        "profit_month": month_stats['profit_month'] or 0,
        "total_debt": debt_row['total_debt'] or 0
    }

def get_shift_summary(user_id):
    conn = get_db_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    results = conn.execute("SELECT payment_method, SUM(total_amount) as total FROM sales WHERE date(sale_date) = ? AND user_id = ? GROUP BY payment_method", (today, user_id)).fetchall()
    conn.close(); return results

def get_all_shifts_history(start_date=None, end_date=None):
    conn = get_db_connection()
    query = """
        SELECT date(s.sale_date) as shift_date, u.username, s.user_id,
               SUM(CASE WHEN s.payment_method LIKE '%كاش%' OR s.payment_method LIKE '%Cash%' THEN s.total_amount ELSE 0 END) as cash_sales,
               SUM(CASE WHEN s.payment_method LIKE '%بنكك%' OR s.payment_method LIKE '%Bankak%' THEN s.total_amount ELSE 0 END) as bankak_sales,
               SUM(CASE WHEN s.payment_method LIKE '%آجل%' OR s.payment_method LIKE '%دين%' OR s.payment_method LIKE '%Debt%' THEN s.total_amount ELSE 0 END) as debt_sales,
               SUM(s.total_amount) as total_sales
        FROM sales s LEFT JOIN users u ON s.user_id = u.user_id WHERE 1=1
    """
    params = []
    if start_date: query += " AND date(s.sale_date) >= ?"; params.append(start_date)
    if end_date: query += " AND date(s.sale_date) <= ?"; params.append(end_date)
    query += " GROUP BY date(s.sale_date), s.user_id ORDER BY shift_date DESC"
    results = conn.execute(query, params).fetchall()
    conn.close(); return results

def get_top_selling_drugs(limit=5):
    conn = get_db_connection()
    results = conn.execute("SELECT d.name, SUM(s.quantity_sold) as total_qty FROM sales s JOIN drugs d ON s.drug_id = d.drug_id GROUP BY s.drug_id ORDER BY total_qty DESC LIMIT ?", (limit,)).fetchall()
    conn.close(); return results

def get_least_selling_drugs(limit=5):
    conn = get_db_connection()
    results = conn.execute("SELECT d.name, SUM(s.quantity_sold) as total_qty FROM sales s JOIN drugs d ON s.drug_id = d.drug_id GROUP BY s.drug_id ORDER BY total_qty ASC LIMIT ?", (limit,)).fetchall()
    conn.close(); return results

def get_stagnant_drugs(days=30):
    conn = get_db_connection()
    target_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    results = conn.execute("SELECT name, quantity FROM drugs WHERE is_active=1 AND drug_id NOT IN (SELECT DISTINCT drug_id FROM sales WHERE date(sale_date) >= ?) ORDER BY quantity DESC LIMIT 10", (target_date,)).fetchall()
    conn.close(); return results

def get_controlled_drugs_report():
    conn = get_db_connection()
    results = conn.execute("SELECT s.sale_date, d.name AS drug_name, d.registration_no, s.quantity_sold, s.doctor_name, s.customer_name, u.username FROM sales s JOIN drugs d ON s.drug_id = d.drug_id JOIN users u ON s.user_id = u.user_id WHERE d.is_controlled = 1 ORDER BY s.sale_date DESC").fetchall()
    conn.close(); return results