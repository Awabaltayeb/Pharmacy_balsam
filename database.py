import sqlite3

DB_NAME = "pharmacy.db"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def initialize_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, salt TEXT NOT NULL, role TEXT DEFAULT 'pharmacist')")
    
    cursor.execute("CREATE TABLE IF NOT EXISTS drugs (drug_id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, barcode TEXT UNIQUE, registration_no TEXT, active_ingredient TEXT, cost_price REAL NOT NULL, price REAL NOT NULL, quantity REAL NOT NULL, units_per_box INTEGER DEFAULT 1, is_controlled INTEGER DEFAULT 0, expiry_date TEXT NOT NULL, is_active INTEGER DEFAULT 1)")
    
    cursor.execute("CREATE TABLE IF NOT EXISTS sales (sale_id INTEGER PRIMARY KEY AUTOINCREMENT, invoice_ref TEXT NOT NULL, sale_date TEXT NOT NULL, drug_id INTEGER, quantity_sold REAL NOT NULL, total_amount REAL NOT NULL, profit REAL NOT NULL, payment_method TEXT NOT NULL, doctor_name TEXT, customer_name TEXT, user_id INTEGER, FOREIGN KEY (drug_id) REFERENCES drugs(drug_id), FOREIGN KEY (user_id) REFERENCES users(user_id))")
    
    cursor.execute("CREATE TABLE IF NOT EXISTS expenses (exp_id INTEGER PRIMARY KEY AUTOINCREMENT, amount REAL NOT NULL, reason TEXT NOT NULL, exp_date TEXT NOT NULL, user_id INTEGER, FOREIGN KEY (user_id) REFERENCES users(user_id))")
    
    cursor.execute("CREATE TABLE IF NOT EXISTS debts (debt_id INTEGER PRIMARY KEY AUTOINCREMENT, customer_name TEXT NOT NULL, total_amount REAL NOT NULL DEFAULT 0, paid_amount REAL NOT NULL DEFAULT 0, last_updated TEXT NOT NULL)")
    
    cursor.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    
    default_settings = [('backup_days', '7'), ('low_stock', '10'), ('expiry_days', '30'), ('pharmacy_name', 'صيدلية بلسم'), ('pharmacy_phone', ''), ('pharmacy_address',''), ('license_no', ''), ('license_expiry', '')]
    for key, val in default_settings:
        cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, val))

    def _safe_add_column(cursor, table, column, col_type):
        try: cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")
        except: pass

    _safe_add_column(cursor, "drugs", "registration_no", "TEXT")
    _safe_add_column(cursor, "drugs", "active_ingredient", "TEXT")
    _safe_add_column(cursor, "sales", "customer_name", "TEXT")

    conn.commit()
    conn.close()