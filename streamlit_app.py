"""ExpenseAI — Clean Modular Entry Point for Streamlit Cloud & Local Execution."""

import importlib
import streamlit as st

# 1. Page Configuration (Must be the very first Streamlit call)
st.set_page_config(
    page_title="ExpenseAI — Intelligent Wealth & Expense OS",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. Core & UI Imports with Safe Hot-Reloading
import database
import pdf_extractor
import ml_engine
import report_generator
import sample_generator
from core import config as core_config
from ui import theme as ui_theme
from ui import components as ui_components
from ui import auth as ui_auth
from ui.pages import (
    overview,
    import_hub,
    ledger,
    merchants,
    planning,
    copilot_insights,
    audit_reports,
)

_APP_BUILD_ID = "20261208_2230"
if st.session_state.get("_loaded_build") != _APP_BUILD_ID:
    for _mod in (
        database, pdf_extractor, ml_engine, report_generator, sample_generator,
        core_config, ui_theme, ui_components, ui_auth,
        overview, import_hub, ledger, merchants, planning, copilot_insights, audit_reports,
    ):
        try:
            importlib.reload(_mod)
        except Exception:
            pass
    st.session_state["_loaded_build"] = _APP_BUILD_ID

# 3. Bootstrap Environment & Design System
core_config.ensure_environment()
ui_theme.inject_theme()

# 4. Initialize Session State
_DEFAULTS = {
    "authenticated": False,
    "user_id": None,
    "user_name": None,
    "user_email": None,
    "copilot_history": [],
    "nav_menu": core_config.NAV_PAGES[0],
}
for k, v in _DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


def _handle_login(user):
    st.session_state.authenticated = True
    st.session_state.user_id = user["id"]
    st.session_state.user_name = user["name"]
    st.session_state.user_email = user["email"]


def _handle_logout():
    st.session_state.authenticated = False
    st.session_state.user_id = None
    st.session_state.user_name = None
    st.session_state.user_email = None
    st.session_state.copilot_history = []
    st.session_state.nav_menu = core_config.NAV_PAGES[0]
    st.rerun()


# 5. Auth Gate
if not st.session_state.authenticated:
    ui_auth.render_auth_screen(_handle_login)
    st.stop()

# 6. Authenticated App Shell & Sidebar Navigation
user_id = st.session_state.user_id
user_name = st.session_state.user_name or "User"
user_email = st.session_state.user_email or "user@local"
live_summary = database.get_dashboard_summary(user_id)

with st.sidebar:
    st.markdown("""
    <div style="display:flex; align-items:center; gap: 10px; padding: 4px 0 14px 0; border-bottom: 1px solid #E2E8F0; margin-bottom: 12px;">
        <div style="width: 38px; height: 38px; background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: white; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 1.15rem;">₹</div>
        <div>
            <div style="font-weight: 800; font-size: 1.1rem; color: #0F172A; line-height: 1.1;">ExpenseAI</div>
            <div style="font-size: 0.7rem; color: #64748B; font-weight: 700; text-transform: uppercase; letter-spacing: 0.4px;">Smart Wealth OS</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Live Vault Snapshot Mini-Card in Sidebar
    net_bal = live_summary.get("balance", 0.0)
    tx_cnt = live_summary.get("total_transactions", 0)
    cat_cnt = len(live_summary.get("category_breakdown", []))
    bal_col = "#10B981" if net_bal >= 0 else "#EF4444"
    st.markdown(f"""
    <div style="padding: 12px 14px; background: linear-gradient(135deg, #F8FAFC 0%, #EFF6FF 100%); border: 1px solid #E2E8F0; border-radius: 12px; margin-bottom: 10px;">
        <div style="font-size: 0.68rem; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: 0.5px;">Live Net Capital</div>
        <div style="font-size: 1.15rem; font-weight: 800; color: {bal_col}; margin-top: 2px;" class="num-mono">₹{net_bal:,.2f}</div>
        <div style="display:flex; justify-content:space-between; font-size:0.72rem; color:#64748B; margin-top:6px; padding-top:6px; border-top:1px solid #E2E8F0;">
            <span><strong>{tx_cnt}</strong> Records</span>
            <span><strong>{cat_cnt}</strong> Categories</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Grouped Executive Pill Navigation
    _DEFAULT_NAV_GROUPS = [
        ("WORKSPACE", [
            ("📊 Financial Overview", "📊  Financial Overview"),
            ("📥 Import Statements", "📥  Import Statements"),
            ("📑 Transaction Ledger", "📑  Transaction Ledger"),
        ]),
        ("PAYEES & PLANNING", [
            ("🏢 Merchants & Payees", "🏢  Merchants & Payees"),
            ("🎯 Budgets & Savings Goals", "🎯  Budgets & Goals"),
        ]),
        ("AI & ADVISORY", [
            ("🧠 AI Insights & Copilot", "🧠  Insights & Copilot"),
            ("📄 AI Audit & Reports", "📄  Audit & Reports"),
        ]),
    ]
    nav_groups = getattr(core_config, "NAV_GROUPS", _DEFAULT_NAV_GROUPS)

    for group_title, items in nav_groups:
        st.markdown(f'<div class="sidebar-group-title">{group_title}</div>', unsafe_allow_html=True)
        for page_key, page_label in items:
            is_active = st.session_state.nav_menu == page_key
            display_label = f"{page_label}  ({tx_cnt})" if page_key == "📑 Transaction Ledger" and tx_cnt > 0 else page_label
            if st.button(
                display_label,
                key=f"nav_btn_{page_key}",
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                st.session_state.nav_menu = page_key
                st.rerun()

    menu_selection = st.session_state.nav_menu

    st.markdown("---")
    avatar_char = (user_name or "U")[0].upper()
    st.markdown(f"""
    <div style="padding: 8px 10px; background: #F1F5F9; border-radius: 8px; font-size: 0.74rem; color: #334155; margin-bottom: 12px;">
        <span class="pulse-beacon"></span>
        <strong>Engine Online</strong> &bull; On-Device AI
    </div>
    <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 10px;">
        <div style="width: 34px; height: 34px; border-radius: 9px; background: #2563EB; color: white; display: flex; align-items: center; justify-content: center; font-weight: 700;">
            {avatar_char}
        </div>
        <div style="flex: 1; overflow: hidden;">
            <div style="font-weight: 700; font-size: 0.85rem; color: #0F172A; text-overflow: ellipsis; overflow: hidden; white-space: nowrap;">{user_name}</div>
            <div style="font-size: 0.72rem; color: #64748B; text-overflow: ellipsis; overflow: hidden; white-space: nowrap;">{user_email}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("🚪 Sign Out", width="stretch", type="secondary"):
        _handle_logout()

# 7. Clean Page Dispatch
PAGE_ROUTER = {
    "📊 Financial Overview": lambda: overview.render(user_id),
    "📥 Import Statements": lambda: import_hub.render(user_id),
    "📑 Transaction Ledger": lambda: ledger.render(user_id),
    "🏢 Merchants & Payees": lambda: merchants.render(user_id),
    "🎯 Budgets & Savings Goals": lambda: planning.render(user_id),
    "🧠 AI Insights & Copilot": lambda: copilot_insights.render(user_id),
    "📄 AI Audit & Reports": lambda: audit_reports.render(user_id, user_name, user_email),
}

handler = PAGE_ROUTER.get(menu_selection)
if handler:
    handler()
