import pandas as pd
import streamlit as st

from ffm import logic, ui

u = ui.require("farmer")
st.title(f"{u['farm_name']}")
if not u["verified"]:
    st.warning("Your farm is waiting for admin approval. You can add produce now; "
               "customers will see it once you are approved.", icon=":material/hourglass_top:")

s = logic.farmer_stats(u["id"])
c1, c2, c3, c4 = st.columns(4)
c1.metric("Earned (delivered)", ui.money(s["earned"]), help=f"After discounts and the {int(logic.COMMISSION*100)}% platform fee.")
c2.metric("Coming to you", ui.money(s["pending_payout"]), help="Orders not yet delivered.")
c3.metric("More than the mandi", ui.money(s["extra_vs_mandi"]),
          help="Extra you earned compared with selling the same quantity at today's mandi price.")
c4.metric(f"Rating ({s['reviews']} review{'s' if s['reviews'] != 1 else ''})", f"⭐ {s['rating']}" if s["rating"] else "—")

if s["new_orders"]:
    st.info(f"You have **{s['new_orders']} new order{'s' if s['new_orders'] > 1 else ''}** waiting for you to accept.")
    st.page_link("views/farmer_orders.py", label="Go to orders", icon=":material/local_shipping:")

a1, a2 = st.columns(2)
with a1:
    st.subheader("Needs attention")
    if not s["low_stock"] and not s["expiring"]:
        st.caption("Nothing right now — stock levels and dates look fine.")
    for p in s["low_stock"]:
        st.markdown(f":orange-badge[Low stock] **{p['name']}** — {ui.qty(p['stock'])} {p['unit']} left")
    for p in s["expiring"]:
        when = "today" if p["days_left"] == 0 else f"in {p['days_left']} day(s)"
        st.markdown(f":blue-badge[♻️ On offer] **{p['name']}** — best before {when}; "
                    f"shown at {int(logic.FRESHNESS_DISCOUNT*100)}% off")
with a2:
    st.subheader("Orders")
    counts = s["status_counts"]
    st.markdown("  \n".join(f"{ui.status_badge(k)} **{v}**" for k, v in counts.items()))

st.subheader("Sales by day")
if s["daily"]:
    ui.bar_chart([{"Day": d["day"], "Sales (₹)": d["sales"]} for d in s["daily"]], "Day", "Sales (₹)")
else:
    st.caption("No sales yet.")

st.subheader("Best sellers")
if s["top_products"]:
    st.dataframe(pd.DataFrame(s["top_products"]).rename(columns={"product": "Product", "qty": "Quantity sold", "revenue": "Sales (₹)"}),
                 hide_index=True, width="stretch",
                 column_config={"Sales (₹)": st.column_config.NumberColumn(format="₹%.2f")})
else:
    st.caption("No sales yet.")
