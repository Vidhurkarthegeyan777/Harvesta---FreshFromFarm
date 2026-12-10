import streamlit as st

from ffm import logic, ui

u = ui.require("customer")
st.title("My orders")
ui.show_flash()

orders = logic.orders_for("customer", u["id"])
if not orders:
    st.info("You have not placed any orders yet.")
    st.stop()

active = [o for o in orders if o["status"] in ("placed", "accepted", "dispatched")]
past = [o for o in orders if o not in active]

def show(o):
    with st.container(border=True):
        h1, h2 = st.columns([3, 1])
        h1.markdown(f"**Order #{o['id']}** · {o['farm_name']} · {o['created_at'][:16]}")
        h2.markdown(ui.status_badge(o["status"]))
        for it in logic.order_items(o["id"]):
            st.markdown(f"- {it['name']} — {ui.qty(it['qty'])} {it['unit']} × {ui.money(it['unit_price'])}"
                        f" = {ui.money(it['line_total'])}" + (f" *({it['offer']})*" if it["offer"] else ""))
        st.markdown(f"<span class='ffm-muted'>Items {ui.money(o['subtotal'])} · discount −{ui.money(o['discount'])} · "
                    f"delivery {ui.money(o['delivery_fee'])} · {o['payment']}</span>  \n**Total {ui.money(o['total'])}**",
                    unsafe_allow_html=True)
        if o["status"] == "cancelled":
            who = "you" if o["cancelled_by"] == "customer" else ("the farmer" if o["cancelled_by"] == "farmer" else "FreshFromFarm")
            st.caption(f"Cancelled by {who}" + (f": {o['cancel_reason']}" if o["cancel_reason"] else ""))
        if o["status"] in logic.CANCELLABLE["customer"]:
            if st.button("Cancel order", key=f"c{o['id']}", icon=":material/cancel:"):
                try:
                    logic.cancel_order(o["id"], "customer", u["id"])
                    ui.flash(f"Order #{o['id']} cancelled.")
                    st.rerun()
                except logic.OrderError as e:
                    st.error(str(e))
        if o["status"] == "delivered":
            if o["rating"]:
                st.caption(f"Your rating: {'⭐' * o['rating']}")
            else:
                with st.form(f"r{o['id']}"):
                    st.markdown("**Rate this farm**")
                    stars = st.feedback("stars", key=f"s{o['id']}")
                    comment = st.text_input("Comment (optional)", key=f"rc{o['id']}")
                    if st.form_submit_button("Submit review"):
                        try:
                            logic.review_order(o["id"], u["id"], (stars or 0) + 1 if stars is not None else 0, comment)
                            ui.flash("Thanks for your review!")
                            st.rerun()
                        except logic.OrderError as e:
                            st.error(str(e))

t1, t2 = st.tabs([f"Active ({len(active)})", f"Past ({len(past)})"])
with t1:
    if not active:
        st.caption("No active orders.")
    for o in active:
        show(o)
with t2:
    if not past:
        st.caption("No past orders.")
    for o in past:
        show(o)
