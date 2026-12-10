import pandas as pd
import streamlit as st

from ffm import logic, ui

ui.require("admin")
st.title("Manage market prices")
st.caption("These reference prices power the market-price page and the farmer/customer savings figures. "
           "Item names and units must match product listings to be compared.")
ui.show_flash()

rows = logic.market_prices()
df = pd.DataFrame(rows)[["name", "category", "unit", "mandi", "retail", "updated_on"]] if rows else \
    pd.DataFrame(columns=["name", "category", "unit", "mandi", "retail", "updated_on"])
edited = st.data_editor(
    df, hide_index=True, width="stretch", num_rows="dynamic", disabled=["updated_on"],
    column_config={
        "name": st.column_config.TextColumn("Item", required=True),
        "category": st.column_config.SelectboxColumn("Category", options=["Vegetables", "Fruits", "Leafy greens",
                                                                          "Grains & pulses", "Dairy", "Others"], required=True),
        "unit": st.column_config.TextColumn("Unit", required=True),
        "mandi": st.column_config.NumberColumn("Mandi (₹)", min_value=0.01, format="₹%.2f", required=True),
        "retail": st.column_config.NumberColumn("Shop (₹)", min_value=0.01, format="₹%.2f", required=True),
        "updated_on": st.column_config.TextColumn("Updated"),
    },
)
if st.button("Save changes", type="primary"):
    errors, saved = [], 0
    for r in edited.to_dict("records"):
        if not r.get("name"):
            continue
        old = next((x for x in rows if x["name"].lower() == str(r["name"]).lower()), None)
        if old and all(old[k] == r[k] for k in ("category", "unit", "mandi", "retail")):
            continue
        try:
            logic.upsert_market_price(str(r["name"]), r["category"] or "Others", r["unit"] or "kg",
                                      float(r["mandi"] or 0), float(r["retail"] or 0))
            saved += 1
        except (logic.OrderError, TypeError, ValueError) as e:
            errors.append(f"{r['name']}: {e}")
    for e in errors:
        st.error(e)
    if not errors:
        ui.flash(f"{saved} price{'s' if saved != 1 else ''} updated.")
        st.rerun()
