import pandas as pd
import streamlit as st

from ffm import logic, ui

st.title("Market prices")
st.caption("What farmers get through the wholesale mandi and what shops charge, "
           "compared with the lowest price on FreshFromFarm today.")

rows = logic.price_comparison()
if not rows:
    st.info("No market prices recorded yet.")
    st.stop()

listed = [r for r in rows if r["farm_price"]]
if listed:
    c1, c2 = st.columns(2)
    c1.metric("Farmers earn on average", f"+{sum(r['farmer_gain_pct'] for r in listed) / len(listed):.0f}%",
              help="Lowest platform price vs the mandi price, averaged over listed items.")
    c2.metric("Customers save on average", f"{sum(r['customer_saving_pct'] for r in listed) / len(listed):.0f}%",
              help="Lowest platform price vs the typical shop price.")

cats = sorted({r["category"] for r in rows})
cat = st.segmented_control("Category", ["All", *cats], default="All")
view = [r for r in rows if cat in (None, "All") or r["category"] == cat]

df = pd.DataFrame([{
    "Item": r["name"], "Unit": r["unit"],
    "Mandi (₹)": r["mandi"], "FreshFromFarm (₹)": r["farm_price"], "Shop (₹)": r["retail"],
    "Farmer gets more": r["farmer_gain_pct"],
    "You save": r["customer_saving_pct"],
    "Sellers": r["sellers"], "Updated": r["updated_on"],
} for r in sorted(view, key=lambda r: r["farm_price"] is None)])
st.dataframe(
    df, hide_index=True, width="stretch",
    column_config={
        "Mandi (₹)": st.column_config.NumberColumn(format="₹%.0f"),
        "FreshFromFarm (₹)": st.column_config.NumberColumn(format="₹%.0f", help="Lowest listed price; blank if nobody sells it today"),
        "Shop (₹)": st.column_config.NumberColumn(format="₹%.0f"),
        "Farmer gets more": st.column_config.NumberColumn(format="+%.0f%%", help="Farm price vs mandi price"),
        "You save": st.column_config.NumberColumn(format="%.0f%%", help="Farm price vs shop price"),
    },
)
st.caption("Prices are per unit and are maintained by the platform admin. "
           "Items showing “None” are not being sold by any farmer right now.")
