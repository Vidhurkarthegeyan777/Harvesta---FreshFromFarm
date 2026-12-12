"""SQLite storage for FreshFromFarm: schema, connection helper and demo data."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "freshfromfarm.db"


def db_path() -> Path:
    return Path(os.environ.get("FFM_DB", DEFAULT_DB))


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    phone         TEXT,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('customer','farmer','admin')),
    location      TEXT,
    farm_name     TEXT,
    verified      INTEGER NOT NULL DEFAULT 0,   -- farmers need admin approval
    active        INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS products (
    id           INTEGER PRIMARY KEY,
    farmer_id    INTEGER NOT NULL REFERENCES users(id),
    name         TEXT NOT NULL,
    category     TEXT NOT NULL,
    unit         TEXT NOT NULL DEFAULT 'kg',
    price        REAL NOT NULL CHECK (price > 0),        -- farmer's price per unit
    stock        REAL NOT NULL CHECK (stock >= 0),
    harvest_date TEXT,
    best_before  TEXT,
    organic      INTEGER NOT NULL DEFAULT 0,
    description  TEXT,
    active       INTEGER NOT NULL DEFAULT 1,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS market_prices (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    category   TEXT NOT NULL,
    unit       TEXT NOT NULL DEFAULT 'kg',
    mandi      REAL NOT NULL,   -- wholesale price the farmer would get via middlemen
    retail     REAL NOT NULL,   -- typical shop price the customer pays
    updated_on TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id           INTEGER PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES users(id),
    farmer_id    INTEGER NOT NULL REFERENCES users(id),
    status       TEXT NOT NULL DEFAULT 'placed'
                 CHECK (status IN ('placed','accepted','dispatched','delivered','cancelled')),
    subtotal     REAL NOT NULL,
    discount     REAL NOT NULL DEFAULT 0,
    delivery_fee REAL NOT NULL DEFAULT 0,
    platform_fee REAL NOT NULL DEFAULT 0,
    total        REAL NOT NULL,
    address      TEXT NOT NULL,
    payment      TEXT NOT NULL,
    cancel_reason TEXT,
    cancelled_by TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS order_items (
    id         INTEGER PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    name       TEXT NOT NULL,
    unit       TEXT NOT NULL,
    qty        REAL NOT NULL,
    unit_price REAL NOT NULL,
    discount   REAL NOT NULL DEFAULT 0,
    offer      TEXT,
    line_total REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS reviews (
    id          INTEGER PRIMARY KEY,
    order_id    INTEGER NOT NULL UNIQUE REFERENCES orders(id),
    customer_id INTEGER NOT NULL REFERENCES users(id),
    farmer_id   INTEGER NOT NULL REFERENCES users(id),
    rating      INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS ix_products_farmer ON products(farmer_id);
CREATE INDEX IF NOT EXISTS ix_orders_customer ON orders(customer_id);
CREATE INDEX IF NOT EXISTS ix_orders_farmer ON orders(farmer_id);
CREATE INDEX IF NOT EXISTS ix_items_order ON order_items(order_id);
"""


def connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def tx():
    """A connection inside one write transaction (BEGIN IMMEDIATE locks out other writers)."""
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def query(sql: str, params: tuple | dict = ()) -> list[dict]:
    conn = connect()
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def query_one(sql: str, params: tuple | dict = ()) -> dict | None:
    rows = query(sql, params)
    return rows[0] if rows else None


def init_db(seed: bool = True) -> None:
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        empty = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    finally:
        conn.close()
    if seed and empty:
        seed_demo()


# ---------------------------------------------------------------- demo data
MARKET = [
    # name, category, unit, mandi (farm-gate via middlemen), retail
    ("Tomato", "Vegetables", "kg", 14, 40),
    ("Potato", "Vegetables", "kg", 12, 30),
    ("Onion", "Vegetables", "kg", 18, 45),
    ("Spinach", "Leafy greens", "bunch", 6, 20),
    ("Coriander", "Leafy greens", "bunch", 5, 15),
    ("Cauliflower", "Vegetables", "piece", 15, 40),
    ("Brinjal", "Vegetables", "kg", 16, 45),
    ("Banana", "Fruits", "dozen", 25, 60),
    ("Mango (Alphonso)", "Fruits", "dozen", 250, 600),
    ("Papaya", "Fruits", "kg", 15, 45),
    ("Rice (Sona Masoori)", "Grains & pulses", "kg", 38, 65),
    ("Toor dal", "Grains & pulses", "kg", 95, 150),
    ("Wheat", "Grains & pulses", "kg", 24, 42),
    ("Cow milk", "Dairy", "litre", 32, 60),
    ("Eggs (country)", "Dairy", "dozen", 60, 110),
    ("Honey", "Others", "500 g", 150, 320),
]


def seed_demo() -> None:
    from .auth import hash_password  # local import avoids a cycle

    today = date.today()
    d = lambda n: (today + timedelta(days=n)).isoformat()  # noqa: E731
    pw = hash_password("demo1234")
    with tx() as c:
        c.execute(
            "INSERT INTO users(name,email,phone,password_hash,role,location,verified) "
            "VALUES (?,?,?,?,?,?,1)",
            ("Platform Admin", "admin@freshfromfarm.test", "9000000000", hash_password("admin1234"), "admin", "Pune"),
        )
        farmers = [
            ("Ramesh Patil", "ramesh@farm.test", "9800000001", "Coimbatore", "Patil Organic Farm", 1),
            ("Lakshmi Devi", "lakshmi@farm.test", "9800000002", "Madurai", "Lakshmi Green Acres", 1),
            ("Gurpreet Singh", "gurpreet@farm.test", "9800000003", "Pollachi", "Singh Grain House", 1),
            ("Anita Kale", "anita@farm.test", "9800000004", "Salem", "Kale Dairy", 0),  # awaits approval
        ]
        fid = {}
        for name, email, phone, loc, farm, ver in farmers:
            cur = c.execute(
                "INSERT INTO users(name,email,phone,password_hash,role,location,farm_name,verified) "
                "VALUES (?,?,?,?,'farmer',?,?,?)",
                (name, email, phone, pw, loc, farm, ver),
            )
            fid[email.split("@")[0]] = cur.lastrowid
        c.execute(
            "INSERT INTO users(name,email,phone,password_hash,role,location,verified) "
            "VALUES ('Priya Sharma','priya@customer.test','9700000001',?,'customer','Pune',1)",
            (pw,),
        )
        products = [
            # farmer, name, category, unit, price, stock, harvest offset, best-before offset, organic, description
            ("ramesh", "Tomato", "Vegetables", "kg", 24, 120, -1, 5, 1, "Vine-ripened desi tomatoes."),
            ("ramesh", "Onion", "Vegetables", "kg", 28, 300, -10, 60, 0, "Red Nashik onions, sun-cured."),
            ("ramesh", "Brinjal", "Vegetables", "kg", 26, 40, -1, 2, 1, "Purple round brinjal, best eaten soon."),
            ("ramesh", "Spinach", "Leafy greens", "bunch", 12, 60, 0, 1, 1, "Picked this morning."),
            ("lakshmi", "Banana", "Fruits", "dozen", 40, 80, -2, 4, 0, "Yelakki bananas."),
            ("lakshmi", "Papaya", "Fruits", "kg", 28, 50, -1, 6, 1, "Red Lady papaya."),
            ("lakshmi", "Coriander", "Leafy greens", "bunch", 9, 100, 0, 2, 1, "Fragrant country coriander."),
            ("lakshmi", "Honey", "Others", "500 g", 240, 25, -30, 365, 1, "Raw forest honey, unprocessed."),
            ("gurpreet", "Wheat", "Grains & pulses", "kg", 32, 800, -40, 180, 0, "Sharbati wheat, cleaned."),
            ("gurpreet", "Rice (Sona Masoori)", "Grains & pulses", "kg", 52, 500, -60, 270, 0, "Aged one season."),
            ("gurpreet", "Toor dal", "Grains & pulses", "kg", 120, 150, -50, 240, 1, "Unpolished toor dal."),
            ("anita", "Cow milk", "Dairy", "litre", 48, 60, 0, 1, 0, "Fresh A2 milk, delivered chilled."),
        ]
        for f, name, cat, unit, price, stock, h, bb, org, desc in products:
            c.execute(
                "INSERT INTO products(farmer_id,name,category,unit,price,stock,harvest_date,best_before,organic,description) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (fid[f], name, cat, unit, price, stock, d(h), d(bb), org, desc),
            )
        for name, cat, unit, mandi, retail in MARKET:
            c.execute(
                "INSERT INTO market_prices(name,category,unit,mandi,retail,updated_on) VALUES (?,?,?,?,?,?)",
                (name, cat, unit, mandi, retail, today.isoformat()),
            )
