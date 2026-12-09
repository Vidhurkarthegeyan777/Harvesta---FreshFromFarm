"""Run with:  python -m pytest -q   (or: python tests/test_logic.py)"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from ffm import auth, db, logic  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db(monkeypatch):
    with tempfile.TemporaryDirectory() as d:
        monkeypatch.setenv("FFM_DB", os.path.join(d, "t.db"))
        db.init_db(seed=True)
        yield


def uid(email):
    return db.query_one("SELECT id FROM users WHERE email=?", (email,))["id"]


def prod(name):
    return db.query_one("SELECT * FROM products WHERE name=?", (name,))


def test_login_and_register():
    assert auth.login("priya@customer.test", "demo1234")["role"] == "customer"
    with pytest.raises(auth.AuthError):
        auth.login("priya@customer.test", "wrong")
    new = auth.register("Test Farmer", "tf@x.in", "9876543210", "longpass1", "farmer", "Pune", "TF Farm")
    assert auth.get_user(new)["verified"] == 0
    with pytest.raises(auth.AuthError):
        auth.register("Dup", "TF@x.in", "", "longpass1", "customer")
    with pytest.raises(auth.AuthError):
        auth.register("Bad", "bad@x.in", "", "x", "admin")


def test_unverified_farmer_hidden():
    names = {p["name"] for p in logic.catalogue()}
    assert "Cow milk" not in names           # Anita is awaiting approval
    logic.set_verified(uid("anita@farm.test"), True)
    assert "Cow milk" in {p["name"] for p in logic.catalogue()}


def test_pricing_rules():
    tomato = logic.get_product(prod("Tomato")["id"])  # best-before in 5 days
    assert logic.line_discount_rate(tomato, 5) == (0.0, "")
    assert logic.line_discount_rate(tomato, 10)[0] == 0.05
    assert logic.line_discount_rate(tomato, 30)[0] == 0.10
    spinach = logic.get_product(prod("Spinach")["id"])  # best-before tomorrow
    assert logic.line_discount_rate(spinach, 1)[0] == 0.20
    assert logic.line_discount_rate(spinach, 30)[0] == 0.20  # best offer, not stacked


def test_checkout_splits_by_farmer_and_reduces_stock():
    cust = uid("priya@customer.test")
    t, b = prod("Tomato"), prod("Banana")
    ids = logic.checkout(cust, {t["id"]: 10, b["id"]: 2}, "12 MG Road, Pune", "Cash on delivery")
    assert len(ids) == 2
    assert prod("Tomato")["stock"] == t["stock"] - 10
    o = db.query_one("SELECT * FROM orders WHERE farmer_id=?", (t["farmer_id"],))
    assert o["subtotal"] == 240 and o["discount"] == 12 and o["delivery_fee"] == 30
    assert o["total"] == 258 and o["platform_fee"] == round(228 * 0.02, 2)


def test_free_delivery_threshold():
    cust = uid("priya@customer.test")
    [oid] = logic.checkout(cust, {prod("Wheat")["id"]: 20}, "addr", "UPI on delivery")
    assert db.query_one("SELECT delivery_fee FROM orders WHERE id=?", (oid,))["delivery_fee"] == 0


def test_cannot_oversell():
    cust = uid("priya@customer.test")
    honey = prod("Honey")
    with pytest.raises(logic.OrderError):
        logic.checkout(cust, {honey["id"]: honey["stock"] + 1}, "addr", "Cash on delivery")
    assert prod("Honey")["stock"] == honey["stock"]   # rolled back


def test_lifecycle_cancel_restores_stock_and_review():
    cust, farmer = uid("priya@customer.test"), uid("ramesh@farm.test")
    onion = prod("Onion")
    [oid] = logic.checkout(cust, {onion["id"]: 5}, "addr", "Cash on delivery")
    logic.cancel_order(oid, "customer", cust)
    assert prod("Onion")["stock"] == onion["stock"]
    with pytest.raises(logic.OrderError):
        logic.cancel_order(oid, "customer", cust)

    [oid] = logic.checkout(cust, {onion["id"]: 5}, "addr", "Cash on delivery")
    with pytest.raises(logic.OrderError):
        logic.advance_order(oid, uid("lakshmi@farm.test"))   # not her order
    with pytest.raises(logic.OrderError):
        logic.cancel_order(oid, "farmer", farmer)             # farmer must give a reason
    assert logic.advance_order(oid, farmer) == "accepted"
    assert logic.advance_order(oid, farmer) == "dispatched"
    with pytest.raises(logic.OrderError):
        logic.cancel_order(oid, "customer", cust)             # too late
    with pytest.raises(logic.OrderError):
        logic.review_order(oid, cust, 5)                      # not delivered yet
    assert logic.advance_order(oid, farmer) == "delivered"
    logic.review_order(oid, cust, 4, "Good onions")
    stats = logic.farmer_stats(farmer)
    assert stats["rating"] == 4 and stats["earned"] > 0 and stats["extra_vs_mandi"] > 0


def test_admin_stats_and_market():
    cust = uid("priya@customer.test")
    logic.checkout(cust, {prod("Spinach")["id"]: 3}, "addr", "Cash on delivery")
    s = logic.admin_stats()
    assert s["rescued_units"] == 3 and s["pending_farmers"] == 1
    cmp = {r["name"]: r for r in logic.price_comparison()}
    assert cmp["Tomato"]["farm_price"] == 24 and cmp["Tomato"]["customer_saving_pct"] == 40.0
    logic.upsert_market_price("Tomato", "Vegetables", "kg", 16, 42)
    assert {m["name"]: m for m in logic.market_prices()}["Tomato"]["mandi"] == 16


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
