"""Reusable UI components for consistent layout, onboarding, and quick actions."""

from datetime import datetime
import html
import streamlit as st
import database
import ml_engine
from core.config import seed_demo_portfolio


def run_financial_audit(transactions_df, budget_utilization=None):
    """Safely executes the AI financial health audit across reload states."""
    if hasattr(ml_engine, "compute_financial_health_audit"):
        return ml_engine.compute_financial_health_audit(transactions_df, budget_utilization)
    if hasattr(ml_engine, "generate_overspending_solutions"):
        return ml_engine.generate_overspending_solutions(transactions_df, budget_utilization)
    return {
        "has_data": False,
        "total_income": 0.0,
        "total_expense": 0.0,
        "balance": 0.0,
        "savings_rate": 0.0,
        "health_grade": "Grade A — Baseline",
        "grade_code": "A",
        "executive_summary": "System ready for analysis.",
        "rule_50_30_20": {},
        "solutions": [],
        "forecast": {"has_forecast": False, "projected_spend": 0.0, "daily_burn_rate": 0.0, "breach_warnings": []},
        "recurring_commitments": {"items": [], "monthly_total": 0.0, "annual_total": 0.0},
        "has_overspending": False,
        "total_overspend_amount": 0.0,
        "overspent_categories": [],
    }


def render_page_header(title, subtitle, kicker="EXPENSEAI • WEALTH OS", user_id=None, show_quick_add=True):
    """Renders a crisp executive page header with an optional Quick Add Transaction popover."""
    col_title, col_action = st.columns([3.2, 1.0])
    with col_title:
        st.markdown(f"""
        <div style="margin-bottom: 6px;">
            <div style="font-size: 0.72rem; font-weight: 800; color: #2563EB; letter-spacing: 0.8px; text-transform: uppercase;">{html.escape(kicker)}</div>
            <h2 style="margin: 2px 0 2px 0; font-weight: 800; color: #0F172A; letter-spacing: -0.4px;">{html.escape(title)}</h2>
            <p style="margin: 0; font-size: 0.88rem; color: #64748B;">{html.escape(subtitle)}</p>
        </div>
        """, unsafe_allow_html=True)

    with col_action:
        if show_quick_add and user_id:
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            with st.popover("⚡ Quick Add", width="stretch"):
                st.markdown("**Record Instant Transaction**")
                with st.form("global_quick_add_form", clear_on_submit=True):
                    qa_type = st.radio("Type", ["expense", "income"], horizontal=True)
                    qa_date = st.date_input("Date", value=datetime.now())
                    qa_desc = st.text_input("Payee / Description", placeholder="e.g. Swiggy, Salary, Metro")
                    qa_cat = st.selectbox("Category", database.ALL_CATEGORIES)
                    qa_amt = st.number_input("Amount (₹)", min_value=1.0, step=50.0, value=250.0, format="%.2f")
                    if st.form_submit_button("Save Record", type="primary", width="stretch"):
                        if not qa_desc.strip():
                            st.error("Please enter a payee or description.")
                        else:
                            ok, msg = database.add_transaction(
                                user_id, qa_date.strftime("%Y-%m-%d"), qa_desc.strip(), qa_cat, qa_type, qa_amt
                            )
                            if ok:
                                st.toast(f"Saved ₹{qa_amt:,.2f} ({qa_desc.strip()})!", icon="✅")
                                st.rerun()
                            else:
                                st.warning(msg)

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)


def render_kpi_card(label, value, subtext="", value_color="#0F172A"):
    """Renders an elevated KPI card using unified fintech typography."""
    st.markdown(f"""
    <div class="metric-box">
        <div class="metric-label">{html.escape(label)}</div>
        <div class="metric-value" style="color: {value_color};">{html.escape(value)}</div>
        <div class="metric-sub">{html.escape(subtext)}</div>
    </div>
    """, unsafe_allow_html=True)


def render_empty_onboarding(user_id, context_label="Unlock Your AI Financial Command Center"):
    """Displays a welcoming empty state with 1-click Sample Load or Statement Import navigation."""
    st.markdown(f"""
    <div class="onboarding-card">
        <div style="font-size: 2.2rem; margin-bottom: 8px;">💳</div>
        <h3 style="margin: 0; font-weight: 800; color: #0F172A;">{html.escape(context_label)}</h3>
        <p style="color: #64748B; font-size: 0.92rem; max-width: 560px; margin: 8px auto 18px auto;">
            Your financial vault is ready. Import a digital PDF/CSV bank statement or load our pre-built realistic portfolio in one click to explore analytics immediately.
        </p>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns([0.8, 1.4, 1.4, 0.8])
    with c2:
        if st.button("🧪 Load Sample Bank Statement Now", type="primary", width="stretch"):
            added = seed_demo_portfolio(user_id)
            st.toast(f"Loaded {added} sample transactions & smart budgets!", icon="🎉")
            st.rerun()
    with c3:
        if st.button("📥 Go to Statement Importer", type="secondary", width="stretch"):
            st.session_state.nav_menu = "📥 Import Statements"
            st.rerun()
