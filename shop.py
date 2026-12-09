import streamlit as st

from ffm import logic, ui

ui.require("customer")
st.title("Fresh produce")
ui.show_flash()

f1, f2, f3, f4 = st.columns([3, 2, 2, 2])
search = f1.text_input("Search", placeholder="Tomato, honey, farm name…", label_visibility="collapsed")
cat = f2.selectbox("Category", ["All categories", *logic.categories()], label_visibility="collapsed")
loc = f3.selectbox("Location", ["All locations", *logic.locations()], label_visibility="collapsed")
sort = f4.selectbox("Sort", ["Freshest", "Price: low to high", "Price: high to low", "Expiring soon"], label_visibility="collapsed")
t1, t2, _ = st.columns([2, 2, 6])
organic = t1.toggle("Organic only")
deals = t2.toggle("Save-from-waste deals")

items = logic.catalogue(search, "" if cat.startswith("All") else cat, "" if loc.startswith("All") else loc,
                        organic, deals, sort)
st.caption(f"{len(items)} item{'s' if len(items) != 1 else ''} · bulk offers: "
           + ", ".join(f"{int(r * 100)}% off {n}+ units" for n, r in reversed(logic.BULK_TIERS)))
if not items:
    st.info("Nothing matches those filters right now.")
    st.stop()

cart = ui.cart()
cols = st.columns(3)
for i, p in enumerate(items):
    with cols[i % 3].container(border=True):
        badges = []
        if p["organic"]:
            badges.append(":green-badge[🌱 Organic]")
        if p["fresh_deal"]:
            left = "today" if p["days_left"] == 0 else f"in {p['days_left']} day{'s' if p['days_left'] > 1 else ''}"
            badges.append(f":orange-badge[♻️ {int(logic.FRESHNESS_DISCOUNT * 100)}% off · best before {left}]")
        st.markdown(f"<p class='ffm-card-title'>{p['name']}</p>", unsafe_allow_html=True)
        st.markdown(" ".join(badges) or "&nbsp;")
        rating = f" · ⭐ {p['rating']}" if p["rating"] else ""
        st.markdown(f"<span class='ffm-muted'>{p['farm_name']} · {p['location']}{rating}</span>", unsafe_allow_html=True)
        price = p["price"] * (1 - logic.FRESHNESS_DISCOUNT) if p["fresh_deal"] else p["price"]
        strike = ""
        if p["fresh_deal"]:
            strike = f"<span class='ffm-strike'>{ui.money(p['price'])}</span>"
        elif p["retail"] and p["retail"] > p["price"]:
            strike = f"<span class='ffm-strike'>shop {ui.money(p['retail'])}</span>"
        st.markdown(f"<span class='ffm-price'>{ui.money(price)}</span> / {p['unit']}{strike}", unsafe_allow_html=True)
        st.caption(f"{p['description'] or ''}  \nHarvested {p['harvest_date'] or '—'} · {ui.qty(p['stock'])} {p['unit']} left")
        q1, q2 = st.columns([1, 1], vertical_alignment="bottom")
        in_cart = cart.get(p["id"], 0)
        lo = min(1.0, float(p["stock"]))
        q = q1.number_input("Qty", min_value=lo, max_value=float(p["stock"]), value=min(max(in_cart, lo), float(p["stock"])),
                            step=1.0, format="%g", key=f"q{p['id']}", label_visibility="collapsed")
        if q2.button("Update cart" if in_cart else "Add to cart", key=f"a{p['id']}", width="stretch",
                     type="secondary" if in_cart else "primary"):
            cart[p["id"]] = q
            ui.flash(f"{ui.qty(q)} {p['unit']} {p['name']} in your cart.")
            st.rerun()
