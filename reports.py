import csv
from database import get_db_connection

def get_sales_report_data(from_date=None, to_date=None, user_id=None):
    conn = get_db_connection()
    query = """
        SELECT s.invoice_ref, s.sale_date, d.name, s.quantity_sold, d.units_per_box,
               s.total_amount, s.profit, s.payment_method,
               s.doctor_name, s.customer_name, u.username
        FROM sales s
        LEFT JOIN drugs d ON s.drug_id  = d.drug_id
        LEFT JOIN users u ON s.user_id  = u.user_id
        WHERE 1=1
    """
    params = []
    if from_date: query += " AND date(s.sale_date) >= ?"; params.append(from_date)
    if to_date: query += " AND date(s.sale_date) <= ?"; params.append(to_date)
    if user_id: query += " AND s.user_id = ?"; params.append(user_id)
    query += " ORDER BY s.sale_date DESC"

    try:
        results = conn.execute(query, params).fetchall()
        return results
    except Exception as e:
        print(f"Error in get_sales_report_data: {e}")
        return []
    finally:
        conn.close()

def export_to_csv(filename="sales_report.csv", from_date=None, to_date=None):
    data = get_sales_report_data(from_date, to_date)
    try:
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(["رقم الفاتورة", "التاريخ", "الدواء", "الكمية المباعة", "الإجمالي", "الربح", "طريقة الدفع", "اسم الطبيب", "اسم العميل", "البائع"])
            for row in data:
                qty = row['quantity_sold']
                units = row['units_per_box'] or 1
                if abs(qty - round(qty)) > 0.001:
                    qty_str = f"{int(round(qty * units))} (شريط)"
                else:
                    qty_str = f"{int(qty)} (علبة)"
                writer.writerow([row['invoice_ref'], row['sale_date'], row['name'], qty_str, round(row['total_amount'], 2), round(row['profit'], 2), row['payment_method'], row['doctor_name'] or '', row['customer_name'] or '', row['username']])
        return True, filename
    except Exception as e:
        return False, str(e)

def get_end_of_day_report():
    from datetime import datetime
    import expenses as exp_module
    conn = get_db_connection()
    today = datetime.now().strftime("%Y-%m-%d")

    sales_rows = conn.execute("SELECT payment_method, SUM(total_amount) AS total, SUM(profit) AS profit FROM sales WHERE date(sale_date) = ? GROUP BY payment_method", (today,)).fetchall()
    invoices = conn.execute("SELECT COUNT(DISTINCT invoice_ref) AS cnt FROM sales WHERE date(sale_date) = ?", (today,)).fetchone()
    conn.close()
    exp_total = exp_module.get_today_expenses()

    return {
        "date": today,
        "sales_rows": sales_rows,
        "invoices": invoices['cnt'] if invoices else 0,
        "expenses": exp_total,
    }