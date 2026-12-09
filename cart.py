import streamlit as st

from ffm import logic, ui

u = ui.require("customer")
st.title("Your cart")
ui.show_flash()
cart = ui.cart()
if not cart:
    st.info("Your cart is empty.")
    st.page_link("views/shop.py", label="Browse fresh produce", icon=":material/storefront:")
    st.stop()

bills, problems = logic.price_cart(cart)
for msg in problems:
    st.warning(msg)
# keep the cart in step with what can actually be bought
cart.clear()
for b in bills:
    for l in b.lines:
        cart[l.product["id"]] = l.qty

st.caption("Each farm packs and delivers its own part of your order, so you get one order per farm.")
grand = 0.0
for b in bills:
    with st.container(border=True):
        st.markdown(f"**{b.farm_name}**")
        for l in b.lines:
            c1, c2, c3, c4 = st.columns([4, 2, 2, 1], vertical_alignment="center")
            c1.markdown(f"{l.product['name']}  \n<span class='ffm-muted'>{ui.money(l.product['price'])} / {l.product['unit']}"
                        + (f" · {l.offer}" if l.offer else "") + "</span>", unsafe_allow_html=True)
            new_q = c2.number_input("Qty", min(1.0, float(l.qty)), float(l.product["stock"]), float(l.qty), 1.0, format="%g",
                                    key=f"cq{l.product['id']}", label_visibility="collapsed")
            if new_q != l.qty:
                cart[l.product["id"]] = new_q
                st.rerun()
            c3.markdown(f"{ui.money(l.total)}" + (f"  \n<span class='ffm-strike'>{ui.money(l.gross)}</span>" if l.discount else ""),
                        unsafe_allow_html=True)
            if c4.button("", icon=":material/delete:", key=f"rm{l.product['id']}", help="Remove"):
                cart.pop(l.product["id"], None)
                st.rerun()
        need = logic.FREE_DELIVERY_FROM - (b.subtotal - b.discount)
        note = "Free delivery" if b.delivery_fee == 0 else f"Delivery {ui.money(b.delivery_fee)} · add {ui.money(need)} more for free delivery"
        st.markdown(f"<span class='ffm-muted'>{note}</span>", unsafe_allow_html=True)
        st.markdown(f"Farm total: **{ui.money(b.total)}**" + (f" (you save {ui.money(b.discount)})" if b.discount else ""))
    grand += b.total

st.subheader(f"To pay: {ui.money(grand)}")
with st.form("checkout"):
    address = st.text_area("Delivery address", placeholder="House, street, area, city, PIN")
    payment = st.radio("Payment", ["Cash on delivery", "UPI on delivery"], horizontal=True)
    if st.form_submit_button("Place order", type="primary"):
        try:
            ids = logic.checkout(u["id"], dict(cart), address, payment)
            cart.clear()
            ui.flash(f"Order{'s' if len(ids) > 1 else ''} placed: " + ", ".join(f"#{i}" for i in ids)
                     + ". The farmer will confirm shortly.")
            st.switch_page("views/my_orders.py")
        except logic.OrderError as e:
            st.error(str(e))
