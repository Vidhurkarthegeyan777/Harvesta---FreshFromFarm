import streamlit as st

from ffm import auth, logic, ui

st.title("FreshFromFarm")
st.subheader("Buy straight from the farmers who grow it.")
st.write(
    "No middlemen: farmers set their own prices and keep more of every sale, "
    "you pay less than at the shop, and produce close to its best-before date "
    "is discounted so it gets eaten instead of thrown away."
)

c1, c2, c3 = st.columns(3)
c1.markdown("**🌾 Fairer for farmers**  \nFarmers list produce and set the price themselves. "
            f"The platform keeps only {int(logic.COMMISSION * 100)}%.")
c2.markdown("**🛒 Cheaper for you**  \nFresh-picked produce, usually well under shop prices. "
            f"Free delivery on orders from {ui.money(logic.FREE_DELIVERY_FROM)} per farm.")
c3.markdown("**♻️ Less waste**  \nItems within "
            f"{logic.FRESHNESS_DAYS} days of their best-before get {int(logic.FRESHNESS_DISCOUNT * 100)}% off.")

st.divider()
ui.show_flash()
signin, signup = st.tabs(["Sign in", "Create an account"])

with signin:
    with st.form("login"):
        email = st.text_input("Email")
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in", type="primary"):
            try:
                ui.login(auth.login(email, pw))
                st.rerun()
            except auth.AuthError as e:
                st.error(str(e))
    with st.expander("Demo accounts"):
        st.markdown(
            "- Customer: `priya@customer.test` / `demo1234`\n"
            "- Farmer: `ramesh@farm.test` / `demo1234` (also `lakshmi@…`, `gurpreet@…`)\n"
            "- Farmer awaiting approval: `anita@farm.test` / `demo1234`\n"
            "- Admin: `admin@freshfromfarm.test` / `admin1234`"
        )

with signup:
    role = st.radio("I want to…", ["Buy produce", "Sell my produce"], horizontal=True)
    with st.form("register"):
        name = st.text_input("Full name")
        email = st.text_input("Email", key="r_email")
        phone = st.text_input("Phone (optional)")
        location = st.text_input("Town / city")
        farm = st.text_input("Farm name") if role == "Sell my produce" else ""
        pw = st.text_input("Password (8+ characters)", type="password", key="r_pw")
        if st.form_submit_button("Create account", type="primary"):
            try:
                r = "farmer" if role == "Sell my produce" else "customer"
                auth.register(name, email, phone, pw, r, location, farm)
                ui.login(auth.login(email, pw))
                if r == "farmer":
                    ui.flash("Welcome! Add your produce now — it will be visible to customers once an admin approves your farm.", "info")
                st.rerun()
            except auth.AuthError as e:
                st.error(str(e))
