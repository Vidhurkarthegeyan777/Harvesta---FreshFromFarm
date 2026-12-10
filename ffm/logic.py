"""Business rules: catalogue, pricing, checkout, order lifecycle and dashboard figures."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date

from . import db

# ---------------------------------------------------------------- pricing rules
BULK_TIERS = [(25, 0.10), (10, 0.05)]   # qty >= n units -> discount
FRESHNESS_DAYS = 2                      # best-before within this many days ...
FRESHNESS_DISCOUNT = 0.20               # ... gets this "save from waste" discount
DELIVERY_FEE = 30.0                     # per farmer order
FREE_DELIVERY_FROM = 500.0              # order value (after discounts) for free delivery
COMMISSION = 0.02                       # platform fee, deducted from the farmer's payout
LOW_STOCK = 10

CANCELLABLE = {
    "customer": {"placed", "accepted"},
    "farmer": {"placed", "accepted"},
    "admin": {"placed", "accepted", "dispatched"},
}
NEXT_STATUS = {"placed": "accepted", "accepted": "dispatched", "dispatched": "delivered"}


class OrderError(ValueError):
    pass


def today() -> date:
    return date.today()


def days_left(best_before: str | None) -> int | None:
    if not best_before:
        return None
    return (date.fromisoformat(best_before) - today()).days


def is_fresh_deal(product: dict) -> bool:
    left = days_left(product.get("best_before"))
    return left is not None and 0 <= left <= FRESHNESS_DAYS


def line_discount_rate(product: dict, qty: float) -> tuple[float, str]:
    """Best single discount for a line (offers do not stack). Returns (rate, label)."""
    offers = [(0.0, "")]
    for min_qty, rate in BULK_TIERS:
        if qty >= min_qty:
            offers.append((rate, f"Bulk {int(rate * 100)}% off ({min_qty}+ {product['unit']})"))
            break
    if is_fresh_deal(product):
        offers.append((FRESHNESS_DISCOUNT, f"Save-from-waste {int(FRESHNESS_DISCOUNT * 100)}% off"))
    return max(offers, key=lambda o: o[0])


def round2(x: float) -> float:
    return round(x + 1e-9, 2)


@dataclass
class Line:
    product: dict
    qty: float
    rate: float
    offer: str

    @property
    def gross(self) -> float:
        return round2(self.product["price"] * self.qty)

    @property
    def discount(self) -> float:
        return round2(self.gross * self.rate)

    @property
    def total(self) -> float:
        return round2(self.gross - self.discount)


@dataclass
class FarmerBill:
    farmer_id: int
    farm_name: str
    lines: list[Line] = field(default_factory=list)

    @property
    def subtotal(self) -> float:
        return round2(sum(l.gross for l in self.lines))

    @property
    def discount(self) -> float:
        return round2(sum(l.discount for l in self.lines))

    @property
    def delivery_fee(self) -> float:
        return 0.0 if self.subtotal - self.discount >= FREE_DELIVERY_FROM else DELIVERY_FEE

    @property
    def total(self) -> float:
        return round2(self.subtotal - self.discount + self.delivery_fee)

    @property
    def commission(self) -> float:
        return round2((self.subtotal - self.discount) * COMMISSION)


# ---------------------------------------------------------------- catalogue
LISTED = """
    SELECT p.*, u.farm_name, u.name AS farmer_name, u.location,
           (SELECT ROUND(AVG(r.rating),1) FROM reviews r WHERE r.farmer_id = u.id) AS rating
    FROM products p JOIN users u ON u.id = p.farmer_id
    WHERE p.active = 1 AND u.active = 1 AND u.verified = 1 AND u.role = 'farmer'
"""


def is_sellable(p: dict) -> bool:
    left = days_left(p.get("best_before"))
    return p["stock"] > 0 and (left is None or left >= 0)


def catalogue(search: str = "", category: str = "", location: str = "",
              organic_only: bool = False, deals_only: bool = False, sort: str = "Freshest") -> list[dict]:
    sql, params = LISTED, []
    if search:
        sql += " AND (p.name LIKE ? OR p.description LIKE ? OR u.farm_name LIKE ?)"
        params += [f"%{search}%"] * 3
    if category:
        sql += " AND p.category = ?"
        params.append(category)
    if location:
        sql += " AND u.location = ?"
        params.append(location)
    if organic_only:
        sql += " AND p.organic = 1"
    rows = [p for p in db.query(sql, tuple(params)) if is_sellable(p)]
    market = market_lookup()
    for p in rows:
        p["fresh_deal"] = is_fresh_deal(p)
        p["days_left"] = days_left(p["best_before"])
        m = market.get(p["name"].lower())
        p["retail"] = m["retail"] if m and m["unit"] == p["unit"] else None
    if deals_only:
        rows = [p for p in rows if p["fresh_deal"]]
    keys = {
        "Freshest": lambda p: p["harvest_date"] or "",
        "Price: low to high": lambda p: p["price"],
        "Price: high to low": lambda p: -p["price"],
        "Expiring soon": lambda p: p["days_left"] if p["days_left"] is not None else 10**6,
    }
    rows.sort(key=keys.get(sort, keys["Freshest"]), reverse=(sort == "Freshest"))
    return rows


def categories() -> list[str]:
    return [r["category"] for r in db.query("SELECT DISTINCT category FROM products ORDER BY category")]


def locations() -> list[str]:
    return [r["location"] for r in db.query(
        "SELECT DISTINCT location FROM users WHERE role='farmer' AND verified=1 AND location <> '' ORDER BY location")]


def get_product(pid: int) -> dict | None:
    return db.query_one(LISTED + " AND p.id = ?", (pid,))


def farmer_products(farmer_id: int) -> list[dict]:
    rows = db.query("SELECT * FROM products WHERE farmer_id = ? ORDER BY active DESC, name", (farmer_id,))
    for p in rows:
        p["days_left"] = days_left(p["best_before"])
    return rows


PRODUCT_FIELDS = ("name", "category", "unit", "price", "stock", "harvest_date", "best_before", "organic", "description")


def _validate_product(data: dict) -> None:
    if not str(data.get("name", "")).strip():
        raise OrderError("Product name is required.")
    if float(data.get("price", 0)) <= 0:
        raise OrderError("Price must be more than zero.")
    if float(data.get("stock", -1)) < 0:
        raise OrderError("Stock cannot be negative.")
    h, b = data.get("harvest_date"), data.get("best_before")
    if h and b and b < h:
        raise OrderError("Best-before date cannot be earlier than the harvest date.")


def save_product(farmer_id: int, data: dict, product_id: int | None = None) -> int:
    _validate_product(data)
    values = [data.get(f) for f in PRODUCT_FIELDS]
    with db.tx() as c:
        if product_id is None:
            cur = c.execute(
                f"INSERT INTO products(farmer_id,{','.join(PRODUCT_FIELDS)}) VALUES (?{',?' * len(PRODUCT_FIELDS)})",
                [farmer_id, *values],
            )
            return cur.lastrowid
        cur = c.execute(
            f"UPDATE products SET {', '.join(f + ' = ?' for f in PRODUCT_FIELDS)} WHERE id = ? AND farmer_id = ?",
            [*values, product_id, farmer_id],
        )
        if cur.rowcount == 0:
            raise OrderError("Product not found.")
        return product_id


def set_product_active(farmer_id: int, product_id: int, active: bool) -> None:
    with db.tx() as c:
        c.execute("UPDATE products SET active = ? WHERE id = ? AND farmer_id = ?", (int(active), product_id, farmer_id))


# ---------------------------------------------------------------- cart & checkout
def price_cart(cart: dict[int, float]) -> tuple[list[FarmerBill], list[str]]:
    """Price a cart {product_id: qty}. Returns bills per farmer and problems (items dropped/limited)."""
    bills: dict[int, FarmerBill] = {}
    problems = []
    for pid, qty in cart.items():
        p = get_product(pid)
        if not p or not is_sellable(p):
            problems.append(f"An item in your cart is no longer available and was left out (#{pid}).")
            continue
        if qty <= 0:
            continue
        if qty > p["stock"]:
            problems.append(f"Only {p['stock']:g} {p['unit']} of {p['name']} left; quantity reduced.")
            qty = p["stock"]
        rate, offer = line_discount_rate(p, qty)
        bill = bills.setdefault(p["farmer_id"], FarmerBill(p["farmer_id"], p["farm_name"]))
        bill.lines.append(Line(p, qty, rate, offer))
    return list(bills.values()), problems


def checkout(customer_id: int, cart: dict[int, float], address: str, payment: str) -> list[int]:
    """Place one order per farmer. Stock is checked and reduced in the same transaction."""
    if not address.strip():
        raise OrderError("Please enter a delivery address.")
    if not cart:
        raise OrderError("Your cart is empty.")
    order_ids = []
    with db.tx() as c:
        bills: dict[int, FarmerBill] = {}
        for pid, qty in cart.items():
            row = c.execute(LISTED + " AND p.id = ?", (pid,)).fetchone()
            p = dict(row) if row else None
            if not p or not is_sellable(p):
                raise OrderError("An item in your cart is no longer available. Please review your cart.")
            if qty <= 0:
                raise OrderError(f"Quantity for {p['name']} must be more than zero.")
            if qty > p["stock"]:
                raise OrderError(f"Only {p['stock']:g} {p['unit']} of {p['name']} is left.")
            rate, offer = line_discount_rate(p, qty)
            bills.setdefault(p["farmer_id"], FarmerBill(p["farmer_id"], p["farm_name"])).lines.append(Line(p, qty, rate, offer))
        for bill in bills.values():
            cur = c.execute(
                "INSERT INTO orders(customer_id,farmer_id,subtotal,discount,delivery_fee,platform_fee,total,address,payment) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (customer_id, bill.farmer_id, bill.subtotal, bill.discount, bill.delivery_fee,
                 bill.commission, bill.total, address.strip(), payment),
            )
            oid = cur.lastrowid
            order_ids.append(oid)
            for l in bill.lines:
                c.execute(
                    "INSERT INTO order_items(order_id,product_id,name,unit,qty,unit_price,discount,offer,line_total) "
                    "VALUES (?,?,?,?,?,?,?,?,?)",
                    (oid, l.product["id"], l.product["name"], l.product["unit"], l.qty,
                     l.product["price"], l.discount, l.offer or None, l.total),
                )
                upd = c.execute("UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                                (l.qty, l.product["id"], l.qty))
                if upd.rowcount != 1:
                    raise OrderError(f"{l.product['name']} just sold out. Please review your cart.")
    return order_ids


# ---------------------------------------------------------------- orders
ORDER_SQL = """
    SELECT o.*, c.name AS customer_name, c.phone AS customer_phone,
           f.name AS farmer_name, f.farm_name, f.phone AS farmer_phone,
           (SELECT rating FROM reviews r WHERE r.order_id = o.id) AS rating
    FROM orders o JOIN users c ON c.id = o.customer_id JOIN users f ON f.id = o.farmer_id
"""


def orders_for(role: str, user_id: int | None = None, status: str = "") -> list[dict]:
    sql, params = ORDER_SQL + " WHERE 1=1", []
    if role == "customer":
        sql += " AND o.customer_id = ?"
        params.append(user_id)
    elif role == "farmer":
        sql += " AND o.farmer_id = ?"
        params.append(user_id)
    if status:
        sql += " AND o.status = ?"
        params.append(status)
    return db.query(sql + " ORDER BY o.id DESC", tuple(params))


def order_items(order_id: int) -> list[dict]:
    return db.query("SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order_id,))


def _load_order(c, order_id: int) -> dict:
    row = c.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not row:
        raise OrderError("Order not found.")
    return dict(row)


def _check_owner(order: dict, role: str, user_id: int) -> None:
    if role == "customer" and order["customer_id"] != user_id:
        raise OrderError("This is not your order.")
    if role == "farmer" and order["farmer_id"] != user_id:
        raise OrderError("This order is not for your farm.")


def advance_order(order_id: int, farmer_id: int) -> str:
    with db.tx() as c:
        o = _load_order(c, order_id)
        _check_owner(o, "farmer", farmer_id)
        nxt = NEXT_STATUS.get(o["status"])
        if not nxt:
            raise OrderError(f"An order that is {o['status']} cannot move forward.")
        c.execute("UPDATE orders SET status = ?, updated_at = datetime('now') WHERE id = ?", (nxt, order_id))
        return nxt


def cancel_order(order_id: int, role: str, user_id: int, reason: str = "") -> None:
    """Cancel and put the stock back on the shelf."""
    with db.tx() as c:
        o = _load_order(c, order_id)
        _check_owner(o, role, user_id)
        if o["status"] not in CANCELLABLE[role]:
            raise OrderError(f"An order that is {o['status']} can no longer be cancelled by a {role}.")
        if role != "customer" and not reason.strip():
            raise OrderError("Please give the customer a reason for cancelling.")
        for item in c.execute("SELECT product_id, qty FROM order_items WHERE order_id = ?", (order_id,)).fetchall():
            c.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (item["qty"], item["product_id"]))
        c.execute(
            "UPDATE orders SET status='cancelled', cancel_reason=?, cancelled_by=?, updated_at=datetime('now') WHERE id=?",
            (reason.strip() or None, role, order_id),
        )


def review_order(order_id: int, customer_id: int, rating: int, comment: str = "") -> None:
    if not 1 <= rating <= 5:
        raise OrderError("Rating must be between 1 and 5.")
    with db.tx() as c:
        o = _load_order(c, order_id)
        _check_owner(o, "customer", customer_id)
        if o["status"] != "delivered":
            raise OrderError("You can review an order once it is delivered.")
        if c.execute("SELECT 1 FROM reviews WHERE order_id = ?", (order_id,)).fetchone():
            raise OrderError("You have already reviewed this order.")
        c.execute("INSERT INTO reviews(order_id,customer_id,farmer_id,rating,comment) VALUES (?,?,?,?,?)",
                  (order_id, customer_id, o["farmer_id"], rating, comment.strip() or None))


# ---------------------------------------------------------------- market prices
def market_prices() -> list[dict]:
    return db.query("SELECT * FROM market_prices ORDER BY category, name")


def market_lookup() -> dict[str, dict]:
    return {m["name"].lower(): m for m in market_prices()}


def upsert_market_price(name: str, category: str, unit: str, mandi: float, retail: float) -> None:
    if not name.strip() or mandi <= 0 or retail <= 0:
        raise OrderError("Name and both prices are required.")
    with db.tx() as c:
        c.execute(
            "INSERT INTO market_prices(name,category,unit,mandi,retail,updated_on) VALUES (?,?,?,?,?,date('now')) "
            "ON CONFLICT(name) DO UPDATE SET category=excluded.category, unit=excluded.unit, "
            "mandi=excluded.mandi, retail=excluded.retail, updated_on=excluded.updated_on",
            (name.strip(), category, unit, mandi, retail),
        )


def price_comparison() -> list[dict]:
    """Per market item: lowest farm price on the platform vs mandi and retail."""
    listed = defaultdict(list)
    for p in catalogue():
        listed[(p["name"].lower(), p["unit"])].append(p["price"])
    out = []
    for m in market_prices():
        prices = listed.get((m["name"].lower(), m["unit"]))
        farm = min(prices) if prices else None
        out.append({
            **m,
            "farm_price": farm,
            "sellers": len(prices or []),
            "farmer_gain_pct": round2((farm - m["mandi"]) / m["mandi"] * 100) if farm else None,
            "customer_saving_pct": round2((m["retail"] - farm) / m["retail"] * 100) if farm else None,
        })
    return out


# ---------------------------------------------------------------- dashboards
def _benefit(items: list[dict]) -> tuple[float, float]:
    """(extra earned by farmers vs mandi, saved by customers vs retail) for order items."""
    market = market_lookup()
    extra = saved = 0.0
    for i in items:
        m = market.get(i["name"].lower())
        if not m or m["unit"] != i["unit"]:
            continue
        paid_per_unit = i["line_total"] / i["qty"] if i["qty"] else 0
        extra += (paid_per_unit - m["mandi"]) * i["qty"]
        saved += (m["retail"] - paid_per_unit) * i["qty"]
    return round2(extra), round2(saved)


def _items_where(where: str, params: tuple) -> list[dict]:
    return db.query(
        "SELECT i.*, o.created_at, o.status FROM order_items i JOIN orders o ON o.id = i.order_id "
        f"WHERE o.status <> 'cancelled' AND {where}", params)


def farmer_stats(farmer_id: int) -> dict:
    orders = orders_for("farmer", farmer_id)
    live = [o for o in orders if o["status"] != "cancelled"]
    delivered = [o for o in live if o["status"] == "delivered"]
    items = _items_where("o.farmer_id = ?", (farmer_id,))
    extra, _ = _benefit(items)
    top = defaultdict(lambda: {"qty": 0.0, "revenue": 0.0})
    for i in items:
        top[i["name"]]["qty"] += i["qty"]
        top[i["name"]]["revenue"] += i["line_total"]
    rating = db.query_one("SELECT ROUND(AVG(rating),1) AS r, COUNT(*) AS n FROM reviews WHERE farmer_id = ?", (farmer_id,))
    products = farmer_products(farmer_id)
    return {
        "earned": round2(sum(o["subtotal"] - o["discount"] - o["platform_fee"] for o in delivered)),
        "pending_payout": round2(sum(o["subtotal"] - o["discount"] - o["platform_fee"] for o in live if o["status"] != "delivered")),
        "orders_total": len(orders),
        "open_orders": sum(o["status"] in ("placed", "accepted", "dispatched") for o in orders),
        "new_orders": sum(o["status"] == "placed" for o in orders),
        "cancelled": sum(o["status"] == "cancelled" for o in orders),
        "extra_vs_mandi": extra,
        "rating": rating["r"], "reviews": rating["n"],
        "status_counts": {s: sum(o["status"] == s for o in orders) for s in ("placed", "accepted", "dispatched", "delivered", "cancelled")},
        "top_products": sorted(({"product": k, **v} for k, v in top.items()), key=lambda r: -r["revenue"]),
        "low_stock": [p for p in products if p["active"] and p["stock"] < LOW_STOCK],
        "expiring": [p for p in products if p["active"] and p["stock"] > 0 and p["days_left"] is not None and p["days_left"] <= FRESHNESS_DAYS],
        "daily": daily_sales("o.farmer_id = ?", (farmer_id,)),
    }


def customer_stats(customer_id: int) -> dict:
    orders = orders_for("customer", customer_id)
    items = _items_where("o.customer_id = ?", (customer_id,))
    _, saved = _benefit(items)
    return {
        "orders": len(orders),
        "spent": round2(sum(o["total"] for o in orders if o["status"] != "cancelled")),
        "saved_vs_retail": saved,
        "farmers_supported": len({o["farmer_id"] for o in orders if o["status"] != "cancelled"}),
    }


def daily_sales(where: str = "1=1", params: tuple = ()) -> list[dict]:
    return db.query(
        "SELECT date(o.created_at) AS day, COUNT(*) AS orders, ROUND(SUM(o.subtotal - o.discount),2) AS sales "
        f"FROM orders o WHERE o.status <> 'cancelled' AND {where} GROUP BY day ORDER BY day", params)


def admin_stats() -> dict:
    orders = orders_for("admin")
    live = [o for o in orders if o["status"] != "cancelled"]
    items = _items_where("1=1", ())
    extra, saved = _benefit(items)
    users = db.query("SELECT role, verified, active FROM users")
    rescued = db.query_one(
        "SELECT COALESCE(SUM(i.qty),0) AS q FROM order_items i JOIN orders o ON o.id=i.order_id "
        "WHERE o.status <> 'cancelled' AND i.offer LIKE 'Save-from-waste%'")
    by_farm = defaultdict(float)
    for o in live:
        by_farm[o["farm_name"]] += o["subtotal"] - o["discount"]
    return {
        "gmv": round2(sum(o["subtotal"] - o["discount"] for o in live)),
        "commission": round2(sum(o["platform_fee"] for o in live if o["status"] == "delivered")),
        "orders": len(orders),
        "open_orders": sum(o["status"] in ("placed", "accepted", "dispatched") for o in orders),
        "cancel_rate": round2(100 * sum(o["status"] == "cancelled" for o in orders) / len(orders)) if orders else 0.0,
        "customers": sum(u["role"] == "customer" for u in users),
        "farmers": sum(u["role"] == "farmer" and u["verified"] for u in users),
        "pending_farmers": sum(u["role"] == "farmer" and not u["verified"] and u["active"] for u in users),
        "farmer_extra": extra,
        "customer_saved": saved,
        "rescued_units": round2(rescued["q"]),
        "daily": daily_sales(),
        "by_farm": sorted(({"farm": k, "sales": round2(v)} for k, v in by_farm.items()), key=lambda r: -r["sales"]),
        "status_counts": {s: sum(o["status"] == s for o in orders) for s in ("placed", "accepted", "dispatched", "delivered", "cancelled")},
    }


# ---------------------------------------------------------------- admin: users
def list_users(role: str = "") -> list[dict]:
    sql = "SELECT id,name,email,phone,role,location,farm_name,verified,active,created_at FROM users"
    if role:
        return db.query(sql + " WHERE role = ? ORDER BY id", (role,))
    return db.query(sql + " ORDER BY id")


def set_verified(user_id: int, verified: bool) -> None:
    with db.tx() as c:
        c.execute("UPDATE users SET verified = ? WHERE id = ? AND role = 'farmer'", (int(verified), user_id))


def set_active(user_id: int, active: bool) -> None:
    with db.tx() as c:
        row = c.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise OrderError("User not found.")
        if row["role"] == "admin":
            raise OrderError("Admin accounts cannot be suspended here.")
        c.execute("UPDATE users SET active = ? WHERE id = ?", (int(active), user_id))
