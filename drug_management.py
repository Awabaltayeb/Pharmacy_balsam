import sqlite3
from database import get_db_connection
from datetime import datetime

def add_drug(name, barcode, cost_price, price, quantity, units_per_box, is_controlled, expiry, registration_no="", active_ingredient=""):
    conn = get_db_connection()
    try:
        conn.execute("""INSERT INTO drugs 
                     (name, barcode, registration_no, active_ingredient, cost_price, price, quantity, units_per_box, is_controlled, expiry_date) 
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
                     (name, barcode or None, registration_no, active_ingredient, float(cost_price), float(price), float(quantity), int(units_per_box), int(is_controlled), expiry))
        conn.commit()
        return True, "Success"
    except sqlite3.IntegrityError:
        return False, "الباركود مستخدم مسبقاً لدواء آخر!"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def update_drug(drug_id, name, barcode, cost_price, price, quantity, units_per_box, is_controlled, expiry, registration_no="", active_ingredient=""):
    conn = get_db_connection()
    try:
        conn.execute("""UPDATE drugs SET 
                     name=?, barcode=?, registration_no=?, active_ingredient=?, cost_price=?, price=?, quantity=?, units_per_box=?, is_controlled=?, expiry_date=? 
                     WHERE drug_id=?""", 
                     (name, barcode or None, registration_no, active_ingredient, float(cost_price), float(price), float(quantity), int(units_per_box), int(is_controlled), expiry, drug_id))
        conn.commit()
        return True, "Success"
    except sqlite3.IntegrityError:
        return False, "الباركود مستخدم مسبقاً لدواء آخر!"
    finally:
        conn.close()

def delete_drug(drug_id):
    conn = get_db_connection()
    stamp = datetime.now().strftime("%Y%m%d%H%M")
    conn.execute(f"UPDATE drugs SET is_active=0, barcode=barcode || '_del_{stamp}' WHERE drug_id=?", (drug_id,))
    conn.commit()
    conn.close()

def get_all_active_drugs():
    conn = get_db_connection()
    drugs = conn.execute("SELECT * FROM drugs WHERE is_active=1 ORDER BY name").fetchall()
    conn.close()
    return drugs

def get_drug_by_id(drug_id):
    conn = get_db_connection()
    result = conn.execute("SELECT * FROM drugs WHERE drug_id=?", (drug_id,)).fetchone()
    conn.close()
    return result

def search_drugs(term):
    conn = get_db_connection()
    like = f"%{term}%"
    results = conn.execute("SELECT * FROM drugs WHERE is_active=1 AND (name LIKE ? OR barcode LIKE ? OR active_ingredient LIKE ?) ORDER BY name", (like, like, like)).fetchall()
    conn.close()
    return results