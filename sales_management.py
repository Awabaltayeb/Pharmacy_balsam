import sqlite3
from datetime import datetime
from database import get_db_connection

def process_cart_sale(user_id, cart_items, payment_method, customer_name=""):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    invoice_ref = datetime.now().strftime("%Y%m%d%H%M%S")
    sale_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        cursor.execute("BEGIN TRANSACTION")
        
        for item in cart_items:
            drug_id = item['drug_id']
            qty_sold = float(item['qty'])
            price = float(item['price'])
            doctor_name = item.get('doctor_name', '')
            
            cursor.execute("SELECT quantity, cost_price, units_per_box FROM drugs WHERE drug_id=?", (drug_id,))
            result = cursor.fetchone()
            if not result: raise ValueError("الدواء غير موجود")
            
            current_qty, cost_price = result['quantity'], result['cost_price']
            if current_qty < qty_sold: raise ValueError(f"الكمية غير كافية للدواء: {item['name']}")
            
            new_qty = current_qty - qty_sold
            line_total = price * qty_sold
            line_profit = line_total - (cost_price * qty_sold)
            
            cursor.execute("UPDATE drugs SET quantity=? WHERE drug_id=?", (new_qty, drug_id))
            
            cursor.execute("""
                INSERT INTO sales (invoice_ref, sale_date, drug_id, quantity_sold, total_amount, profit, payment_method, doctor_name, customer_name, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (invoice_ref, sale_date, drug_id, qty_sold, line_total, line_profit, payment_method, doctor_name, customer_name, user_id))

        if payment_method.startswith("آجل") and customer_name:
            invoice_total = sum(float(i['price']) * float(i['qty']) for i in cart_items)
            cursor.execute("SELECT debt_id, total_amount FROM debts WHERE customer_name=?", (customer_name,))
            existing = cursor.fetchone()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if existing:
                cursor.execute("UPDATE debts SET total_amount=total_amount+?, last_updated=? WHERE debt_id=?", (invoice_total, now, existing['debt_id']))
            else:
                cursor.execute("INSERT INTO debts (customer_name, total_amount, paid_amount, last_updated) VALUES (?, ?, 0, ?)", (customer_name, invoice_total, now))

        conn.commit()
        return "Success", invoice_ref
        
    except ValueError as ve:
        conn.rollback(); return str(ve), None
    except Exception as e:
        conn.rollback(); return f"خطأ غير متوقع: {str(e)}", None
    finally:
        conn.close()

def pay_debt(customer_name, amount):
    conn = get_db_connection()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE debts SET paid_amount=paid_amount+?, last_updated=? WHERE customer_name=?", (amount, now, customer_name))
    conn.commit(); conn.close()

def get_all_debts():
    conn = get_db_connection()
    results = conn.execute("SELECT customer_name, total_amount, paid_amount, (total_amount - paid_amount) AS remaining, last_updated FROM debts WHERE (total_amount - paid_amount) > 0 ORDER BY remaining DESC").fetchall()
    conn.close(); return results