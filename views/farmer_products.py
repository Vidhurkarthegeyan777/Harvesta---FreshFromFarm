from __future__ import annotations
from datetime import date, timedelta

import streamlit as st

from ffm import logic, ui

u = ui.require("farmer")
st.title("My produce")
ui.show_flash()

UNITS = ["kg", "g", "500 g", "litre", "dozen", "piece", "bunch", "quintal"]
CATS = ["Vegetables", "Fruits", "Leafy greens", "Grains & pulses", "Dairy", "Others"]
market = logic.market_lookup()


def product_form(key: str, p: dict | None = None):
    p = p or {}
    with st.form(key, clear_on_submit=p == {}):
        c1, c2, c3 = st.columns(3)
        name = c1.text_input("Product name", p.get("name", ""))
        cat_i = CATS.index(p["category"]) if p.get("category") in CATS else 0
        category = c2.selectbox("Category", CATS, index=cat_i)
        unit_i = UNITS.index(p["unit"]) if p.get("unit") in UNITS else 0
        unit = c3.selectbox("Sold per", UNITS, index=unit_i)
        c4, c5, c6, c7 = st.columns(4)
        price = c4.number_input("Your price (₹ per unit)", min_value=0.0, value=float(p.get("price", 0)), step=1.0)
        stock = c5.number_input("Quantity available", min_value=0.0, value=float(p.get("stock", 0)), step=1.0)
        h = date.fromisoformat(p["harvest_date"]) if p.get("harvest_date") else date.today()
        b = date.fromisoformat(p["best_before"]) if p.get("best_before") else date.today() + timedelta(days=5)
        harvest = c6.date_input("Harvested on", h)
        best = c7.date_input("Best before", b)
        organic = st.checkbox("Organically grown", bool(p.get("organic", 0)))
        desc = st.text_area("Short description", p.get("description") or "", max_chars=200)
        m = market.get(name.lower().strip()) if name else None
        if m:
            st.caption(f"Market reference for {m['name']} per {m['unit']}: mandi {ui.money(m['mandi'])}, "
                       f"shop {ui.money(m['retail'])}. A price in between is good for you and the customer.")
        if st.form_submit_button("Save" if p else "Add to my listings", type="primary"):
            try:
                logic.save_product(u["id"], {
                    "name": name.strip(), "category": category, "unit": unit, "price": price, "stock": stock,
                    "harvest_date": harvest.isoformat(), "best_before": best.isoformat(),
                    "organic": int(organic), "description": desc.strip(),
                }, p.get("id"))
                ui.flash(f"{name.strip()} saved.")
                st.rerun()
            except logic.OrderError as e:
                st.error(str(e))


with st.expander("➕ Add new produce", expanded=not logic.farmer_products(u["id"])):
    product_form("new")

products = logic.farmer_products(u["id"])
if not products:
    st.info("You have not listed anything yet.")
    st.stop()

for p in products:
    with st.container(border=True):
        c1, c2, c3 = st.columns([4, 3, 2], vertical_alignment="center")
        tags = []
        if not p["active"]:
            tags.append(":gray-badge[Hidden]")
        if p["stock"] <= 0:
            tags.append(":red-badge[Sold out]")
        elif p["stock"] < logic.LOW_STOCK:
            tags.append(":orange-badge[Low stock]")
        if p["days_left"] is not None and p["days_left"] < 0:
            tags.append(":red-badge[Past best-before — not shown]")
        elif p["days_left"] is not None and p["days_left"] <= logic.FRESHNESS_DAYS:
            tags.append(f":blue-badge[♻️ {int(logic.FRESHNESS_DISCOUNT*100)}% waste-saver offer]")
        c1.markdown(f"**{p['name']}** {' '.join(tags)}  \n<span class='ffm-muted'>{p['category']}"
                    f"{' · organic' if p['organic'] else ''} · best before {p['best_before'] or '—'}</span>",
                    unsafe_allow_html=True)
        c2.markdown(f"{ui.money(p['price'])} / {p['unit']}  \n{ui.qty(p['stock'])} {p['unit']} in stock")
        label = "Hide" if p["active"] else "Show"
        if c3.button(label, key=f"t{p['id']}", icon=":material/visibility_off:" if p["active"] else ":material/visibility:",
                     width="stretch"):
            logic.set_product_active(u["id"], p["id"], not p["active"])
            ui.flash(f"{p['name']} is now {'hidden from' if p['active'] else 'visible to'} customers.")
            st.rerun()
        with st.expander("Edit"):
            product_form(f"e{p['id']}", p)
