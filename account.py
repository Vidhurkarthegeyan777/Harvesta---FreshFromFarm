import streamlit as st

from ffm import auth, logic, ui

u = ui.user()
st.title("My account")
c1, c2 = st.columns(2)
with c1:
    st.markdown(f"**Name:** {u['name']}  \n**Email:** {u['email']}  \n**Phone:** {u['phone'] or '—'}  \n"
                f"**Location:** {u['location'] or '—'}  \n**Member since:** {u['created_at'][:10]}")
    if u["role"] == "farmer":
        st.markdown(f"**Farm:** {u['farm_name']}")
        if u["verified"]:
            st.success("Your farm is verified.", icon=":material/verified:")
        else:
            st.warning("Your farm is waiting for admin approval. Your produce will be visible to customers once approved.")
    if u["role"] == "customer":
        s = logic.customer_stats(u["id"])
        st.divider()
        a, b, c = st.columns(3)
        a.metric("Orders", s["orders"])
        b.metric("Saved vs shop prices", ui.money(s["saved_vs_retail"]))
        c.metric("Farmers supported", s["farmers_supported"])
with c2:
    with st.form("pw", clear_on_submit=True):
        st.markdown("**Change password**")
        old = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password")
        if st.form_submit_button("Update password"):
            try:
                auth.change_password(u["id"], old, new)
                st.success("Password updated.")
            except auth.AuthError as e:
                st.error(str(e))
