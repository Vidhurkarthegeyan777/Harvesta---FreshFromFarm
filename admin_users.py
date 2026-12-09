import pandas as pd
import streamlit as st

from ffm import logic, ui

me = ui.require("admin")
st.title("Farmers & customers")
ui.show_flash()

pending = [f for f in logic.list_users("farmer") if not f["verified"] and f["active"]]
st.subheader(f"Farmer applications ({len(pending)})")
if not pending:
    st.caption("No farms waiting for approval.")
for f in pending:
    with st.container(border=True):
        c1, c2, c3 = st.columns([4, 1, 1], vertical_alignment="center")
        n = len(logic.farmer_products(f["id"]))
        c1.markdown(f"**{f['farm_name']}** — {f['name']}  \n<span class='ffm-muted'>{f['location'] or '—'} · "
                    f"{f['email']} · {f['phone'] or 'no phone'} · {n} product(s) listed · joined {f['created_at'][:10]}</span>",
                    unsafe_allow_html=True)
        if c2.button("Approve", key=f"ap{f['id']}", type="primary", width="stretch"):
            logic.set_verified(f["id"], True)
            ui.flash(f"{f['farm_name']} approved; its produce is now visible.")
            st.rerun()
        if c3.button("Reject", key=f"rj{f['id']}", width="stretch"):
            logic.set_active(f["id"], False)
            ui.flash(f"{f['farm_name']} rejected and deactivated.", "info")
            st.rerun()

st.subheader("All accounts")
role = st.segmented_control("Show", ["All", "farmer", "customer", "admin"], default="All")
users = logic.list_users("" if role in (None, "All") else role)
df = pd.DataFrame(users)
if df.empty:
    st.caption("No accounts.")
    st.stop()
df["status"] = df.apply(lambda r: "Suspended" if not r["active"] else ("Awaiting approval" if not r["verified"] else "Active"), axis=1)
st.dataframe(df[["id", "name", "role", "farm_name", "email", "phone", "location", "status", "created_at"]],
             hide_index=True, width="stretch",
             column_config={"id": "ID", "farm_name": "Farm", "created_at": "Joined", "name": "Name", "role": "Role",
                            "email": "Email", "phone": "Phone", "location": "Location", "status": "Status"})

st.markdown("**Suspend or restore an account**")
choices = {f"#{x['id']} {x['name']} ({x['role']})": x for x in users if x["role"] != "admin"}
if choices:
    c1, c2, c3 = st.columns([3, 1, 1], vertical_alignment="bottom")
    pick = choices[c1.selectbox("Account", list(choices))]
    if c2.button("Suspend", disabled=not pick["active"], width="stretch"):
        logic.set_active(pick["id"], False)
        ui.flash(f"{pick['name']} suspended.", "info")
        st.rerun()
    if c3.button("Restore", disabled=bool(pick["active"]), width="stretch"):
        logic.set_active(pick["id"], True)
        ui.flash(f"{pick['name']} restored.")
        st.rerun()
