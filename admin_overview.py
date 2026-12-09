import streamlit as st

from ffm import logic, ui

ui.require("admin")
st.title("Platform overview")
s = logic.admin_stats()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Sales through the platform", ui.money(s["gmv"]), help="Value of all non-cancelled orders, after discounts.")
c2.metric("Platform fees earned", ui.money(s["commission"]), help="From delivered orders.")
c3.metric(f"Orders ({s['open_orders']} open)", s["orders"])
c4.metric("Cancellation rate", f"{s['cancel_rate']:.0f}%")

st.subheader("Impact")
i1, i2, i3 = st.columns(3)
i1.metric("Farmers earned beyond mandi", ui.money(s["farmer_extra"]))
i2.metric("Customers saved vs shops", ui.money(s["customer_saved"]))
i3.metric("Units sold before going to waste", ui.qty(s["rescued_units"]),
          help="Units sold with the save-from-waste discount.")

u1, u2, u3 = st.columns(3)
u1.metric("Verified farmers", s["farmers"])
u2.metric("Customers", s["customers"])
u3.metric("Farmers awaiting approval", s["pending_farmers"])
if s["pending_farmers"]:
    st.page_link("views/admin_users.py", label="Review farmer applications", icon=":material/how_to_reg:")

l, r = st.columns(2)
with l:
    st.subheader("Sales by day")
    if s["daily"]:
        ui.bar_chart([{"Day": d["day"], "Sales (₹)": d["sales"]} for d in s["daily"]], "Day", "Sales (₹)")
    else:
        st.caption("No sales yet.")
with r:
    st.subheader("Sales by farm")
    if s["by_farm"]:
        ui.bar_chart([{"Farm": d["farm"], "Sales (₹)": d["sales"]} for d in s["by_farm"]], "Farm", "Sales (₹)", horizontal=True)
    else:
        st.caption("No sales yet.")

st.subheader("Orders by status")
st.markdown("   ".join(f"{ui.status_badge(k)} **{v}**" for k, v in s["status_counts"].items()))
