"""Builds data/ops.db: the synthetic Order/Invoice/CRM DB (owned by Finance in C1).

All data is synthetic. Run: python data/seed_db.py
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "ops.db"

SCHEMA = """
CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    segment     TEXT NOT NULL,
    phone       TEXT NOT NULL,
    email       TEXT NOT NULL
);
CREATE TABLE orders (
    order_id    TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    status      TEXT NOT NULL,
    order_date  TEXT NOT NULL,
    delivery_date TEXT,
    amount      REAL NOT NULL
);
CREATE TABLE invoices (
    invoice_id  TEXT PRIMARY KEY,
    order_id    TEXT NOT NULL REFERENCES orders(order_id),
    amount      REAL NOT NULL,
    due_date    TEXT NOT NULL,
    paid        INTEGER NOT NULL
);
"""

CUSTOMERS = [
    ("CUST-000001", "Al Noor Trading (synthetic)", "Business", "+966 55 123 4567", "accounts@alnoor.example"),
    ("CUST-000002", "Faisal Retail (synthetic)", "Retail", "+966 50 987 6543", "faisal.retail@example.com"),
    ("CUST-000003", "Desert Logistics (synthetic)", "Business", "+966 54 222 3344", "ops@desertlog.example"),
]
ORDERS = [
    ("ORD-000045", "CUST-000001", "Shipped", "2026-12-01", None, 12500.00),
    ("ORD-000046", "CUST-000002", "Processing", "2026-12-10", None, 840.50),
    ("ORD-000047", "CUST-000003", "Delivered", "2026-11-18", "2026-11-22", 3299.00),
]
INVOICES = [
    ("INV-000123", "ORD-000045", 12500.00, "2026-12-31", 0),
    ("INV-000124", "ORD-000046", 840.50, "2027-01-09", 0),
    ("INV-000125", "ORD-000047", 3299.00, "2026-12-22", 1),
]


def main() -> None:
    DB_PATH.unlink(missing_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO customers VALUES (?,?,?,?,?)", CUSTOMERS)
    con.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?)", ORDERS)
    con.executemany("INSERT INTO invoices VALUES (?,?,?,?,?)", INVOICES)
    con.commit()
    con.close()
    print(f"Seeded {DB_PATH}")


if __name__ == "__main__":
    main()
