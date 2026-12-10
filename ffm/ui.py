"""Shared Streamlit helpers: session, header, formatting."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from . import auth

LOGO = Path(__file__).resolve().parent.parent / "assets" / "logo.svg"
GREEN = "#2E7D32"

STATUS_LABEL = {
    "placed": ("🆕", "Placed", "blue"),
    "accepted": ("✅", "Accepted", "green"),
    "dispatched": ("🚚", "On the way", "orange"),
    "delivered": ("📦", "Delivered", "green"),
    "cancelled": ("✖️", "Cancelled", "red"),
}

CSS = """
<style>
.block-container {padding-top: 2rem;}
.ffm-card-title {font-weight: 600; font-size: 1.05rem; margin-bottom: 0;}
.ffm-muted {color: #5f6b5f; font-size: 0.85rem;}
.ffm-price {font-size: 1.25rem; font-weight: 700; color: #1B5E20;}
.ffm-strike {text-decoration: line-through; color: #8a8a8a; font-size: 0.85rem; margin-left: .4rem;}
</style>
"""


def money(x: float | None) -> str:
    if x is None:
        return "—"
    return f"₹{x:,.2f}".replace(".00", "")


def qty(x: float) -> str:
    return f"{x:g}"


def user() -> dict | None:
    return st.session_state.get("user")


def refresh_user() -> None:
    """Reload the signed-in user so suspensions and approvals take effect immediately."""
    u = user()
    if u:
        fresh = auth.get_user(u["id"])
        if not fresh or not fresh["active"]:
            logout()
            st.warning("Your account is no longer active.")
        else:
            st.session_state["user"] = fresh


def login(u: dict) -> None:
    st.session_state["user"] = u
    st.session_state.setdefault("cart", {})


def logout() -> None:
    for k in ("user", "cart"):
        st.session_state.pop(k, None)


def cart() -> dict[int, float]:
    return st.session_state.setdefault("cart", {})


def cart_count() -> int:
    return len(cart())


def setup_page() -> None:
    st.set_page_config(page_title="FreshFromFarm", page_icon=str(LOGO), layout="wide")
    st.logo(str(LOGO), size="large")
    st.markdown(CSS, unsafe_allow_html=True)


def status_badge(status: str) -> str:
    icon, label, color = STATUS_LABEL[status]
    return f":{color}-badge[{icon} {label}]"


def require(role: str) -> dict:
    u = user()
    if not u or u["role"] != role:
        st.error("Please sign in with the right account to see this page.")
        st.stop()
    return u


def flash(msg: str, kind: str = "success") -> None:
    """Show a message after the next rerun."""
    st.session_state["_flash"] = (msg, kind)


def show_flash() -> None:
    f = st.session_state.pop("_flash", None)
    if f:
        getattr(st, f[1])(f[0])


def bar_chart(rows: list[dict], x: str, y: str, horizontal: bool = False, height: int = 260) -> None:
    """Single-series bar chart: thin bars with rounded ends, value tooltip, recessive grid."""
    import altair as alt
    import pandas as pd

    df = pd.DataFrame(rows)
    cat = alt.X(f"{x}:N", title=None, sort="-y" if horizontal else None, axis=alt.Axis(labelAngle=0))
    val = alt.Y(f"{y}:Q", title=y, axis=alt.Axis(gridColor="#E6EBE6", tickCount=4))
    if horizontal:
        cat = alt.Y(f"{x}:N", title=None, sort="-x")
        val = alt.X(f"{y}:Q", title=y, axis=alt.Axis(gridColor="#E6EBE6", tickCount=4))
    mark = alt.Chart(df).mark_bar(color=GREEN, size=22, cornerRadiusEnd=4)
    chart = mark.encode(
        **({"y": cat, "x": val} if horizontal else {"x": cat, "y": val}),
        tooltip=[alt.Tooltip(f"{x}:N"), alt.Tooltip(f"{y}:Q", format=",.2f")],
    ).properties(height=height).configure_view(strokeWidth=0)
    st.altair_chart(chart, use_container_width=True)
