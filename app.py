"""FreshFromFarm — farm-to-customer marketplace.  Run:  streamlit run app.py"""
import streamlit as st

from ffm import db, ui

ui.setup_page()


@st.cache_resource
def _init():
    db.init_db(seed=True)
    return True


_init()
ui.refresh_user()
u = ui.user()

market = st.Page("views/market.py", title="Market prices", icon=":material/trending_up:")
account = st.Page("views/account.py", title="My account", icon=":material/person:")

if u is None:
    pages = [st.Page("views/home.py", title="Welcome", icon=":material/home:", default=True), market]
elif u["role"] == "customer":
    n = ui.cart_count()
    pages = {
        "Shop": [
            st.Page("views/shop.py", title="Fresh produce", icon=":material/storefront:", default=True),
            st.Page("views/cart.py", title=f"Cart ({n})" if n else "Cart", icon=":material/shopping_cart:"),
            st.Page("views/my_orders.py", title="My orders", icon=":material/receipt_long:"),
            market,
        ],
        "Account": [account],
    }
elif u["role"] == "farmer":
    pages = {
        "My farm": [
            st.Page("views/farmer_dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
            st.Page("views/farmer_products.py", title="My produce", icon=":material/eco:"),
            st.Page("views/farmer_orders.py", title="Orders", icon=":material/local_shipping:"),
            market,
        ],
        "Account": [account],
    }
else:
    pages = {
        "Admin": [
            st.Page("views/admin_overview.py", title="Overview", icon=":material/monitoring:", default=True),
            st.Page("views/admin_users.py", title="Farmers & customers", icon=":material/group:"),
            st.Page("views/admin_orders.py", title="All orders", icon=":material/list_alt:"),
            st.Page("views/admin_market.py", title="Manage market prices", icon=":material/price_change:"),
            market,
        ],
        "Account": [account],
    }

if u:
    with st.sidebar:
        who = u["farm_name"] if u["role"] == "farmer" else u["name"]
        st.caption(f"Signed in as **{who}** · {u['role']}")
        if st.button("Sign out", icon=":material/logout:", width="stretch"):
            ui.logout()
            st.rerun()

st.navigation(pages).run()
