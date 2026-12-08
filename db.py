"""SQLite database initialization, seeding, and schema inspection."""

from __future__ import annotations

import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "store.db"


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    region TEXT NOT NULL,
    plan_tier TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_price REAL NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    order_date TEXT NOT NULL,
    status TEXT NOT NULL,
    total_amount REAL NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);
"""

CUSTOMERS_DATA = [
    (1, "Acme Corp", "billing@acme.io", "North America", "Enterprise", "2024-09-12"),
    (2, "Nordic Cloud AB", "finance@nordiccloud.se", "Europe", "Pro", "2024-10-03"),
    (3, "Sakura Systems", "ops@sakurasys.jp", "APAC", "Enterprise", "2024-11-18"),
    (4, "Andes Retail", "tech@andesretail.cl", "LATAM", "Starter", "2024-12-05"),
    (5, "Beacon Health", "ap@beaconhealth.com", "North America", "Pro", "2025-01-09"),
    (6, "Rhine Logistics", "it@rhinelogistics.de", "Europe", "Enterprise", "2025-01-22"),
    (7, "Southern Cross AI", "team@southerncross.au", "APAC", "Pro", "2025-02-14"),
    (8, "Solis Energy", "admin@solisenergy.br", "LATAM", "Starter", "2025-03-01"),
]

PRODUCTS_DATA = [
    (1, "Core Platform Seat", "SaaS Subscription", 49.00, 1),
    (2, "Enterprise Analytics Suite", "SaaS Subscription", 299.00, 1),
    (3, "AI Copilot Add-on", "Add-on", 79.00, 1),
    (4, "Dedicated SSO & Audit Log", "Add-on", 149.00, 1),
    (5, "API Rate Boost Pack", "Add-on", 99.00, 1),
    (6, "Onboarding Workshop", "Consulting", 500.00, 1),
    (7, "Migration Support Package", "Consulting", 850.00, 1),
    (8, "Legacy Connector License", "SaaS Subscription", 120.00, 0),
]

ORDER_ITEMS_DATA = [
    # Order 1: 2*299 + 1*149 + 2*79 = 905.00
    (1, 1, 2, 2, 299.00),
    (2, 1, 4, 1, 149.00),
    (3, 1, 3, 2, 79.00),
    # Order 2: 4*49 + 2*99 = 394.00
    (4, 2, 1, 4, 49.00),
    (5, 2, 5, 2, 99.00),
    # Order 3: 1*299 + 1*850 + 1*99 = 1248.00
    (6, 3, 2, 1, 299.00),
    (7, 3, 7, 1, 850.00),
    (8, 3, 5, 1, 99.00),
    # Order 4: 3*49 = 147.00
    (9, 4, 1, 3, 49.00),
    # Order 5: 2*299 = 598.00
    (10, 5, 2, 2, 299.00),
    # Order 6: 1*500 + 2*299 + 2*149 = 1396.00
    (11, 6, 6, 1, 500.00),
    (12, 6, 2, 2, 299.00),
    (13, 6, 4, 2, 149.00),
    # Order 7: 1*299 = 299.00
    (14, 7, 2, 1, 299.00),
    # Order 8: 5*49 + 2*79 = 403.00
    (15, 8, 1, 5, 49.00),
    (16, 8, 3, 2, 79.00),
    # Order 9: 1*500 + 1*149 + 1*99 = 748.00
    (17, 9, 6, 1, 500.00),
    (18, 9, 4, 1, 149.00),
    (19, 9, 5, 1, 99.00),
    # Order 10: 3*49 + 1*99 = 246.00
    (20, 10, 1, 3, 49.00),
    (21, 10, 5, 1, 99.00),
    # Order 11: 3*299 = 897.00
    (22, 11, 2, 3, 299.00),
    # Order 12: 4*49 + 2*79 + 1*99 = 453.00
    (23, 12, 1, 4, 49.00),
    (24, 12, 3, 2, 79.00),
    (25, 12, 5, 1, 99.00),
]

ORDERS_DATA = [
    (1, 1, "2025-01-15", "completed", 905.00),
    (2, 2, "2025-01-20", "completed", 394.00),
    (3, 3, "2025-02-04", "completed", 1248.00),
    (4, 4, "2025-02-11", "cancelled", 147.00),
    (5, 5, "2025-02-19", "completed", 598.00),
    (6, 6, "2025-03-03", "completed", 1396.00),
    (7, 1, "2025-03-18", "refunded", 299.00),
    (8, 7, "2025-03-27", "completed", 403.00),
    (9, 2, "2025-04-08", "completed", 748.00),
    (10, 8, "2025-04-16", "pending", 246.00),
    (11, 3, "2025-05-02", "completed", 897.00),
    (12, 5, "2025-05-14", "completed", 453.00),
]


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> Path:
    """Create tables and idempotently seed sample SaaS/e-commerce data."""
    resolved_path = Path(db_path)
    resolved_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(resolved_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_SQL)

        conn.executemany(
            """
            INSERT OR IGNORE INTO customers (id, name, email, region, plan_tier, created_at)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            CUSTOMERS_DATA,
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO products (id, name, category, unit_price, is_active)
            VALUES (?, ?, ?, ?, ?);
            """,
            PRODUCTS_DATA,
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO orders (id, customer_id, order_date, status, total_amount)
            VALUES (?, ?, ?, ?, ?);
            """,
            ORDERS_DATA,
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO order_items (id, order_id, product_id, quantity, unit_price)
            VALUES (?, ?, ?, ?, ?);
            """,
            ORDER_ITEMS_DATA,
        )
        conn.commit()

    return resolved_path


def get_schema(db_path: str | Path = DEFAULT_DB_PATH) -> str:
    """Dynamically extract CREATE TABLE statements from sqlite_master."""
    resolved_path = Path(db_path)
    if not resolved_path.exists():
        init_db(resolved_path)

    with sqlite3.connect(f"file:{resolved_path}?mode=ro", uri=True) as conn:
        rows = conn.execute(
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
              AND sql IS NOT NULL
            ORDER BY rowid;
            """
        ).fetchall()

    return "\n\n".join(row[0].strip() for row in rows if row[0])


if __name__ == "__main__":
    path = init_db()
    with sqlite3.connect(path) as conn:
        counts = {
            table: conn.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0]
            for table in ("customers", "products", "orders", "order_items")
        }
    total = sum(counts.values())
    print(f"Initialized {path} ({total} total rows): {counts}")
