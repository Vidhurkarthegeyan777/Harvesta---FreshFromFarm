import streamlit as st

from ffm import logic, ui

u = ui.require("farmer")
st.title("Orders")
ui.show_flash()

ACTION = {"placed": "Accept order", "accepted": "Mark as dispatched", "dispatched": "Mark as delivered"}
orders = logic.orders_for("farmer", u["id"])
groups = {
    "New": [o for o in orders if o["status"] == "placed"],
    "To deliver": [o for o in orders if o["status"] in ("accepted", "dispatched")],
    "Completed": [o for o in orders if o["status"] == "delivered"],
    "Cancelled": [o for o in orders if o["status"] == "cancelled"],
}
tabs = st.tabs([f"{k} ({len(v)})" for k, v in groups.items()])
for tab, (name, group) in zip(tabs, groups.items()):
    with tab:
        if not group:
            st.caption("No orders here.")
        for o in group:
            with st.container(border=True):
                h1, h2 = st.columns([3, 1])
                h1.markdown(f"**Order #{o['id']}** · {o['created_at'][:16]}  \n"
                            f"{o['customer_name']} · {o['customer_phone'] or 'no phone'}  \n"
                            f"<span class='ffm-muted'>📍 {o['address']} · {o['payment']}</span>", unsafe_allow_html=True)
                h2.markdown(ui.status_badge(o["status"]))
                for it in logic.order_items(o["id"]):
                    st.markdown(f"- **{ui.qty(it['qty'])} {it['unit']}** {it['name']} — {ui.money(it['line_total'])}"
                                + (f" *({it['offer']})*" if it["offer"] else ""))
                payout = o["subtotal"] - o["discount"] - o["platform_fee"]
                st.markdown(f"<span class='ffm-muted'>Customer pays {ui.money(o['total'])} · "
                            f"your payout {ui.money(payout)} (after {ui.money(o['platform_fee'])} platform fee)</span>",
                            unsafe_allow_html=True)
                if o["rating"]:
                    st.caption(f"Customer rating: {'⭐' * o['rating']}")
                if o["status"] == "cancelled":
                    st.caption(f"Cancelled by {o['cancelled_by']}" + (f": {o['cancel_reason']}" if o["cancel_reason"] else ""))
                if o["status"] in ACTION:
                    b1, b2 = st.columns([1, 2])
                    if b1.button(ACTION[o["status"]], key=f"adv{o['id']}", type="primary", width="stretch"):
                        try:
                            new = logic.advance_order(o["id"], u["id"])
                            ui.flash(f"Order #{o['id']} is now {ui.STATUS_LABEL[new][1].lower()}.")
                            st.rerun()
                        except logic.OrderError as e:
                            st.error(str(e))
                    if o["status"] in logic.CANCELLABLE["farmer"]:
                        with b2.popover("Can't fulfil this order", icon=":material/cancel:"):
                            reason = st.text_input("Reason for the customer", key=f"why{o['id']}",
                                                   placeholder="e.g. Crop damaged by rain")
                            if st.button("Cancel order", key=f"cx{o['id']}"):
                                try:
                                    logic.cancel_order(o["id"], "farmer", u["id"], reason)
                                    ui.flash(f"Order #{o['id']} cancelled; stock was returned to your listing.")
                                    st.rerun()
                                except logic.OrderError as e:
                                    st.error(str(e))
