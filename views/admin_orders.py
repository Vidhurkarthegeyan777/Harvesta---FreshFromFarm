import pandas as pd
import streamlit as st

from ffm import logic, ui

me = ui.require("admin")
st.title("All orders")
ui.show_flash()

status = st.segmented_control("Status", ["All", *ui.STATUS_LABEL], default="All",
                              format_func=lambda s: s if s == "All" else ui.STATUS_LABEL[s][1])
orders = logic.orders_for("admin", status="" if status in (None, "All") else status)
if not orders:
    st.caption("No orders.")
    st.stop()

df = pd.DataFrame([{
    "Order": o["id"], "Placed": o["created_at"][:16], "Customer": o["customer_name"], "Farm": o["farm_name"],
    "Status": ui.STATUS_LABEL[o["status"]][1], "Total (₹)": o["total"], "Discount (₹)": o["discount"],
    "Fee (₹)": o["platform_fee"], "Payment": o["payment"],
} for o in orders])
st.dataframe(df, hide_index=True, width="stretch",
             column_config={c: st.column_config.NumberColumn(format="₹%.2f") for c in ("Total (₹)", "Discount (₹)", "Fee (₹)")})
st.download_button("Download CSV", df.to_csv(index=False).encode(), "orders.csv", "text/csv", icon=":material/download:")

st.subheader("Order details")
by_id = {o["id"]: o for o in orders}
oid = st.selectbox("Order", list(by_id), format_func=lambda i: f"#{i} · {by_id[i]['customer_name']} → {by_id[i]['farm_name']}")
o = by_id[oid]
with st.container(border=True):
    st.markdown(f"{ui.status_badge(o['status'])}  \n**Customer:** {o['customer_name']} ({o['customer_phone'] or '—'})  \n"
                f"**Farm:** {o['farm_name']} ({o['farmer_phone'] or '—'})  \n**Address:** {o['address']}")
    for it in logic.order_items(oid):
        st.markdown(f"- {ui.qty(it['qty'])} {it['unit']} {it['name']} — {ui.money(it['line_total'])}"
                    + (f" *({it['offer']})*" if it["offer"] else ""))
    if o["status"] == "cancelled":
        st.caption(f"Cancelled by {o['cancelled_by']}" + (f": {o['cancel_reason']}" if o["cancel_reason"] else ""))
    if o["status"] in logic.CANCELLABLE["admin"]:
        reason = st.text_input("Reason (shown to customer and farmer)", key=f"ar{oid}")
        if st.button("Cancel this order", key=f"ac{oid}"):
            try:
                logic.cancel_order(oid, "admin", me["id"], reason)
                ui.flash(f"Order #{oid} cancelled and stock returned.")
                st.rerun()
            except logic.OrderError as e:
                st.error(str(e))
