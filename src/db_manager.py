# db_manager.py
import sqlite3
import shutil
from datetime import datetime

DB_NAME = "smart_inventory.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # ۱. جدول کالاها
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            serial_number TEXT,
            category TEXT NOT NULL,
            quantity REAL NOT NULL,
            buy_price REAL NOT NULL,
            sell_price REAL NOT NULL,
            reorder_level REAL NOT NULL
        )
    ''')
    
    # ۲. جدول تراکنش‌ها (ثبت وضعیت فیزیکی و سایت مخابراتی مقصد)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            type TEXT NOT NULL,          -- 'IN' یا 'OUT'
            quantity REAL NOT NULL,
            item_status TEXT NOT NULL,   -- 'New', 'Used', 'Faulty'
            destination_site TEXT,       -- نام سایت مقصد یا پروژه
            timestamp TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def add_product(name, serial_number, category, quantity, buy_price, sell_price, reorder_level, item_status):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO products (name, serial_number, category, quantity, buy_price, sell_price, reorder_level)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (name, serial_number, category, quantity, buy_price, sell_price, reorder_level))
    
    product_id = cursor.lastrowid
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # ثبت تراکنش اولیه ورود به انبار مرکزی
    cursor.execute('''
        INSERT INTO transactions (product_id, type, quantity, item_status, destination_site, timestamp)
        VALUES (?, 'IN', ?, ?, 'Main Warehouse', ?)
    ''', (product_id, quantity, item_status, timestamp))
    
    conn.commit()
    conn.close()

def get_all_products():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products")
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_stock(product_id, amount, transaction_type, item_status, destination_site):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT quantity FROM products WHERE id = ?", (product_id,))
    current_qty = cursor.fetchone()[0]
    
    if transaction_type == 'IN':
        new_qty = current_qty + amount
    elif transaction_type == 'OUT':
        new_qty = current_qty - amount
        if new_qty < 0:
            conn.close()
            return False, "🚨 خطا: موجودی انبار برای این خروج کافی نیست!"
            
    cursor.execute("UPDATE products SET quantity = ? WHERE id = ?", (new_qty, product_id))
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute('''
        INSERT INTO transactions (product_id, type, quantity, item_status, destination_site, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (product_id, transaction_type, amount, item_status, destination_site, timestamp))
    
    conn.commit()
    conn.close()
    return True, "✅ موجودی انبار و تراکنش با موفقیت ثبت شد."

def delete_product(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM transactions WHERE product_id = ?', (product_id,))
    cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()

def backup_database():
    """پشتیبان‌گیری خودکار از فایل دیتابیس با زمان دقیق"""
    try:
        backup_name = f"backup_smart_inventory_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        shutil.copyfile(DB_NAME, backup_name)
        return True, backup_name
    except Exception as e:
        return False, str(e)