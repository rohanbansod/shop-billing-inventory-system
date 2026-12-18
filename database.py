"""
database.py
-----------
All database work lives here: connecting, creating tables, adding sample data.
We use SQLite because it comes built into Python (nothing to install, no server).
The database is one file called retailedge.db that is created automatically.

Every shop keeps its own data. The shops table holds one row per shop, and
products, bills and users all carry a shop_id, so one shop can never see or
change another shop's records.
"""
import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash

# Path of the database file (same folder as this file)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "retailedge.db")

DEMO_SHOP_NAME = "RetailEdge Demo Shop"


def get_db():
    """Open a connection. rows can be read like dictionaries: row["name"]."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _columns(conn, table):
    """The column names a table has right now (used for simple upgrades)."""
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def _add_column_if_missing(conn, table, column, ddl):
    """Older database files do not have shop_id yet. Add it, keep the old rows."""
    if column not in _columns(conn, table):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {ddl}")


def init_db():
    """Create the tables (only if they do not exist) and add sample data once."""
    conn = get_db()

    # shops: one row per shop. Every other table points back to this.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS shops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")

    # users: people who can log in. role is 'owner' or 'biller'.
    # shop_id says which shop this user belongs to - and only that shop.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shop_id INTEGER NOT NULL DEFAULT 1,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL
        )""")

    # products: items the shop sells. stock = how many are left now
    conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shop_id INTEGER NOT NULL DEFAULT 1,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            gst_percent REAL NOT NULL DEFAULT 0,
            stock INTEGER NOT NULL DEFAULT 0,
            reorder_level INTEGER NOT NULL DEFAULT 5
        )""")

    # bills: one row per sale (the header of the invoice)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shop_id INTEGER NOT NULL DEFAULT 1,
            bill_date TEXT NOT NULL,
            customer_name TEXT,
            subtotal REAL NOT NULL,
            gst_total REAL NOT NULL,
            total REAL NOT NULL,
            created_by TEXT NOT NULL
        )""")

    # bill_items: the lines inside each bill (one row per product sold)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bill_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id INTEGER NOT NULL REFERENCES bills(id),
            product_id INTEGER NOT NULL REFERENCES products(id),
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            gst_percent REAL NOT NULL,
            amount REAL NOT NULL
        )""")

    # stock_log: history of every stock change (restock or sale)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stock_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            change INTEGER NOT NULL,
            reason TEXT NOT NULL,
            log_date TEXT NOT NULL
        )""")

    # Upgrade an older database file that was made before shops existed:
    # everything already there belongs to the demo shop (id 1).
    _add_column_if_missing(conn, "users", "shop_id", "shop_id INTEGER NOT NULL DEFAULT 1")
    _add_column_if_missing(conn, "products", "shop_id", "shop_id INTEGER NOT NULL DEFAULT 1")
    _add_column_if_missing(conn, "bills", "shop_id", "shop_id INTEGER NOT NULL DEFAULT 1")

    conn.execute("CREATE INDEX IF NOT EXISTS idx_products_shop ON products(shop_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_bills_shop ON bills(shop_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_users_shop ON users(shop_id)")

    # The demo shop always exists: the college demo accounts live in it.
    demo_shop = conn.execute("SELECT id FROM shops ORDER BY id LIMIT 1").fetchone()
    if demo_shop is None:
        conn.execute("INSERT INTO shops (name, created_at) VALUES (?,?)",
                     (DEMO_SHOP_NAME, _now()))
        demo_shop_id = 1
    else:
        demo_shop_id = demo_shop["id"]
    conn.commit()

    # Add sample data only the first time (when there are no users yet)
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.execute("""INSERT INTO users (shop_id, username, password_hash, full_name, role)
                        VALUES (?,?,?,?,?)""",
                     (demo_shop_id, "owner", generate_password_hash("owner123"), "Shop Owner", "owner"))
        conn.execute("""INSERT INTO users (shop_id, username, password_hash, full_name, role)
                        VALUES (?,?,?,?,?)""",
                     (demo_shop_id, "biller", generate_password_hash("biller123"), "Counter Biller", "biller"))

        sample_products = [
            # name, category, price, gst%, stock, reorder level
            ("Basmati Rice 5kg", "Grocery", 450, 5, 40, 10),
            ("Sunflower Oil 1L", "Grocery", 160, 5, 30, 10),
            ("Sugar 1kg", "Grocery", 48, 5, 50, 15),
            ("Tea Powder 250g", "Grocery", 120, 5, 25, 8),
            ("Notebook A4", "Stationery", 60, 12, 60, 20),
            ("Blue Pen (Pack of 10)", "Stationery", 80, 12, 35, 10),
            ("Soap Bar", "Personal Care", 40, 18, 45, 15),
            ("Shampoo 200ml", "Personal Care", 140, 18, 4, 8),   # low stock on purpose
            ("Biscuit Packet", "Snacks", 20, 12, 3, 10),         # low stock on purpose
            ("Cold Drink 750ml", "Beverages", 45, 28, 20, 10),
        ]
        for p in sample_products:
            conn.execute("""INSERT INTO products
                (shop_id, name, category, price, gst_percent, stock, reorder_level)
                VALUES (?,?,?,?,?,?,?)""", (demo_shop_id,) + p)
        conn.commit()
    conn.close()


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
