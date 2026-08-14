import sqlite3
import json
from datetime import datetime

DEFAULT_SETTINGS = {
    "bot_name": "AI Магазин",
    "welcome_message": "Добро пожаловать в наш автоматизированный магазин! Здесь вы можете просмотреть товары и сделать заказ.",
    "ai_prompt": "Ты — вежливый AI-ассистент в интернет-магазине. Твоя задача — отвечать на вопросы покупателей по поводу товаров. Используй только информацию о товарах, предоставленную в каталоге. Если товара нет или информации недостаточно, вежливо предложи обратиться к администратору.",
    "admin_id": "",
    "openai_api_key": ""
}

def get_connection(db_path='sales.db'):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()

        # 1. Settings Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')

        # 2. Products Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                price REAL NOT NULL,
                category TEXT NOT NULL,
                image_url TEXT
            )
        ''')

        # 3. Users Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                registered_at TEXT
            )
        ''')

        # 4. Cart Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cart (
                user_id INTEGER,
                product_id INTEGER,
                quantity INTEGER,
                PRIMARY KEY (user_id, product_id),
                FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
            )
        ''')

        # 5. Orders Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                items TEXT NOT NULL, -- JSON formatted list of items
                total_price REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'new', -- new, paid, completed, cancelled
                customer_name TEXT,
                customer_phone TEXT,
                customer_address TEXT,
                created_at TEXT
            )
        ''')

        # Initialize default settings if not exists
        for key, val in DEFAULT_SETTINGS.items():
            cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, str(val)))

        conn.commit()

# Settings Operations
def get_setting(key, default=None, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row['value'] if row else default

def set_setting(key, value, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
        conn.commit()

# Products Operations
def add_product(name, description, price, category, image_url=None, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO products (name, description, price, category, image_url)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, description, float(price), category, image_url))
        conn.commit()
        return cursor.lastrowid

def get_products(category=None, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        if category:
            cursor.execute("SELECT * FROM products WHERE category = ?", (category,))
        else:
            cursor.execute("SELECT * FROM products")
        return [dict(row) for row in cursor.fetchall()]

def get_product_by_id(product_id, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

def delete_product(product_id, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
        cursor.execute("DELETE FROM cart WHERE product_id = ?", (product_id,))
        conn.commit()

def get_categories(db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM products WHERE category IS NOT NULL AND category != ''")
        return [row['category'] for row in cursor.fetchall()]

# Users Operations
def register_user(user_id, username, first_name, last_name, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        registered_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute('''
            INSERT OR IGNORE INTO users (user_id, username, first_name, last_name, registered_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name, registered_at))
        conn.commit()

def get_all_users(db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users")
        return [dict(row) for row in cursor.fetchall()]

# Cart Operations
def add_to_cart(user_id, product_id, quantity=1, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        # Check if already in cart
        cursor.execute("SELECT quantity FROM cart WHERE user_id = ? AND product_id = ?", (user_id, product_id))
        row = cursor.fetchone()
        if row:
            new_qty = row['quantity'] + quantity
            cursor.execute("UPDATE cart SET quantity = ? WHERE user_id = ? AND product_id = ?", (new_qty, user_id, product_id))
        else:
            cursor.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)", (user_id, product_id, quantity))
        conn.commit()

def get_cart(user_id, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT c.product_id, p.name, p.price, c.quantity
            FROM cart c
            JOIN products p ON c.product_id = p.id
            WHERE c.user_id = ?
        ''', (user_id,))
        return [dict(row) for row in cursor.fetchall()]

def update_cart_quantity(user_id, product_id, quantity, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        if quantity <= 0:
            cursor.execute("DELETE FROM cart WHERE user_id = ? AND product_id = ?", (user_id, product_id))
        else:
            cursor.execute("UPDATE cart SET quantity = ? WHERE user_id = ? AND product_id = ?", (quantity, user_id, product_id))
        conn.commit()

def remove_from_cart(user_id, product_id, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM cart WHERE user_id = ? AND product_id = ?", (user_id, product_id))
        conn.commit()

def clear_cart(user_id, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))
        conn.commit()

# Orders Operations
def create_order(user_id, items_list, total_price, customer_name, customer_phone, customer_address, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        items_json = json.dumps(items_list)
        cursor.execute('''
            INSERT INTO orders (user_id, items, total_price, status, customer_name, customer_phone, customer_address, created_at)
            VALUES (?, ?, ?, 'new', ?, ?, ?, ?)
        ''', (user_id, items_json, total_price, customer_name, customer_phone, customer_address, created_at))
        conn.commit()
        return cursor.lastrowid

def get_orders(user_id=None, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        if user_id:
            cursor.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (user_id,))
        else:
            cursor.execute("SELECT * FROM orders ORDER BY id DESC")
        return [dict(row) for row in cursor.fetchall()]

def get_order_by_id(order_id, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

def update_order_status(order_id, status, db_path='sales.db'):
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        conn.commit()
