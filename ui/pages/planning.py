"""Page 5: Budgets & Savings Goals — Spending Ceilings, Smart Limits & Wealth Targets."""

import time
import calendar
from datetime import datetime
import pandas as pd
import streamlit as st

import database
import ml_engine
from core.config import get_user_available_months
from ui.components import render_page_header, render_kpi_card


def render(user_id):
    """Renders Category Budget Guardrails and Savings Goals."""
    render_page_header(
        title="Budgets & Savings Goals",
        subtitle="Calibrate monthly category limits, track safe daily burn allowance, and achieve wealth targets",
        kicker="FINANCIAL PLANNING",
        user_id=user_id,
    )

    curr_month = datetime.now().strftime("%Y-%m")
    available_months = get_user_available_months(user_id)

    tab_budgets, tab_goals = st.tabs(["🛡️ Category Budget Guardrails", "💎 Savings Goals & Targets"])

    with tab_budgets:
        sel_col, _ = st.columns([1.2, 2.8])
        with sel_col:
            sel_month = st.selectbox("Audit Month", available_months)

        util = database.get_budget_utilization(user_id, sel_month)

        b1, b2, b3, b4 = st.columns(4)
        with b1:
            render_kpi_card("Total Allocated", f"₹{util['total_budget']:,.2f}", f"Month: {sel_month}")
        with b2:
            render_kpi_card("Total Spent", f"₹{util['total_spent']:,.2f}", "Tracked debits", "#EF4444")
        with b3:
            rem_col = "#10B981" if util["remaining_budget"] >= 0 else "#EF4444"
            render_kpi_card("Remaining Limit", f"₹{util['remaining_budget']:,.2f}", "Available headroom", rem_col)
        with b4:
            render_kpi_card("Overall Pace", f"{util['overall_percentage']}%", "Monthly utilization", "#2563EB")

        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
        st.progress(min(100.0, util["overall_percentage"]) / 100.0)

        # Safe Daily Allowance Banner
        today = datetime.now()
        if sel_month == curr_month:
            _, last_day = calendar.monthrange(today.year, today.month)
            days_left = max(1, last_day - today.day + 1)
            safe_daily = max(0.0, util["remaining_budget"] / days_left)
            st.markdown(f"""
            <div style="padding: 13px 18px; background: #ECFDF5; border: 1px solid #A7F3D0; border-radius: 12px; margin: 12px 0;">
                🌱 <strong>Safe Daily Spending Allowance:</strong> You can spend up to <strong>₹{safe_daily:,.2f}/day</strong> across all categories for the remaining {days_left} days of {sel_month}.
            </div>
            """, unsafe_allow_html=True)

        # Controls Row: Manual Limit vs AI Auto-Calibrator
        act1, act2 = st.columns([1.3, 1.0])
        with act1:
            with st.expander("⚙️ Set / Adjust Category Limit", expanded=False):
                with st.form("set_budget_form"):
                    sb1, sb2 = st.columns(2)
                    with sb1:
                        b_cat = st.selectbox("Category", database.DEFAULT_BUDGET_CATEGORIES)
                    with sb2:
                        b_limit = st.number_input("Monthly Limit (₹)", min_value=0.0, step=500.0, value=3000.0)
                    if st.form_submit_button("Save Budget Limit", type="primary", width="stretch"):
                        database.set_budget(user_id, b_cat, sel_month, b_limit)
                        st.toast(f"Budget set: {b_cat} → ₹{b_limit:,.2f}", icon="🎯")
                        time.sleep(0.3)
                        st.rerun()

        with act2:
            with st.expander("✨ AI Smart Budget Auto-Calibrator", expanded=False):
                st.caption("Generates realistic category caps from your historical spending & 50/30/20 rules.")
                if st.button("🚀 Apply AI Recommended Limits", type="primary", width="stretch"):
                    all_txs = database.get_transactions(user_id)
                    df_b = pd.DataFrame(all_txs) if all_txs else pd.DataFrame()
                    rec_caps = ml_engine.suggest_smart_budgets(df_b)
                    for r_cat, r_amt in rec_caps.items():
                        database.set_budget(user_id, r_cat, sel_month, r_amt)
                    st.toast(f"Calibrated {len(rec_caps)} budgets for {sel_month}!", icon="✨")
                    time.sleep(0.4)
                    st.rerun()

        st.markdown("##### Category Guardrail Cards")
        b_cols = st.columns(3)
        for idx, item in enumerate(util["items"]):
            with b_cols[idx % 3]:
                cat_name = item["category"]
                allocated = item["allocated"]
                spent = item["spent"]
                remaining = item["remaining"]
                pct = item["percentage"]

                border_col = "#E2E8F0"
                bg_col = "#FFFFFF"
                if item["status"] == "exceeded":
                    border_col = "#FECACA"
                    bg_col = "#FFFDFD"
                elif item["status"] == "warning":
                    border_col = "#FDE68A"
                    bg_col = "#FFFDFA"

                st.markdown(f"""
                <div style="padding: 16px; border-radius: 12px; border: 1px solid {border_col}; background: {bg_col}; margin-bottom: 8px;">
                    <div style="font-weight: 800; font-size: 0.98rem; color: #0F172A;">{cat_name}</div>
                    <div style="font-size: 0.78rem; color: #64748B;">Allocated: ₹{allocated:,.2f}</div>
                    <div style="display:flex; justify-content:space-between; margin-top: 8px; font-size: 0.85rem;">
                        <span style="color: #EF4444; font-weight: 700;">Spent: ₹{spent:,.2f}</span>
                        <span style="color: {'#10B981' if remaining >= 0 else '#EF4444'}; font-weight: 700;">
                            {'Left: ₹' if remaining >= 0 else 'Over: ₹'}{abs(remaining):,.2f}
                        </span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                st.progress(min(100.0, pct) / 100.0)
                if item["status"] == "exceeded":
                    st.error(f"⚠️ Overrun ({pct}%)")
                elif item["status"] == "warning":
                    st.warning(f"🔔 Caution ({pct}%)")

    with tab_goals:
        summary_g = database.get_dashboard_summary(user_id)
        avg_monthly_savings = max(1.0, summary_g.get("monthly_savings", 0.0))

        with st.expander("➕ Launch a New Savings Goal", expanded=False):
            with st.form("create_goal_form", clear_on_submit=True):
                g1, g2, g3, g4 = st.columns(4)
                with g1:
                    g_name = st.text_input("Goal Name", placeholder="e.g. Emergency Fund")
                with g2:
                    g_target = st.number_input("Target (₹)", min_value=100.0, step=1000.0, value=50000.0)
                with g3:
                    g_init = st.number_input("Initial Deposit (₹)", min_value=0.0, step=500.0, value=0.0)
                with g4:
                    g_cat = st.selectbox("Tag", ["Safety Net", "Travel & Vacation", "Tech & Gear", "Education", "Investment", "Home"])
                if st.form_submit_button("Create Savings Target", type="primary", width="stretch"):
                    if g_name.strip():
                        ok_g, _ = database.create_savings_goal(user_id, g_name.strip(), g_target, g_init, category=g_cat)
                        if ok_g:
                            st.toast(f"Created goal: {g_name.strip()}", icon="💎")
                            time.sleep(0.3)
                            st.rerun()

        goals = database.get_savings_goals(user_id)
        if not goals:
            st.info("No active savings goals yet. Create your first wealth target above!")
            return

        g_cols = st.columns(2)
        for idx, g in enumerate(goals):
            with g_cols[idx % 2]:
                rem_g = g["remaining"]
                est_months = (rem_g / avg_monthly_savings) if summary_g.get("monthly_savings", 0) > 0 else 0
                eta_str = (
                    f"Est. {est_months:.1f} months at current savings pace"
                    if est_months > 0
                    else "Build positive net surplus to calculate ETA"
                )
                st.markdown(f"""
                <div class="surface-card" style="margin-bottom: 8px;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <div>
                            <span style="font-size:0.72rem; font-weight:700; color:#2563EB; text-transform:uppercase;">{g['category']}</span>
                            <div style="font-weight:800; font-size:1.05rem; color:#0F172A;">{g['name']}</div>
                        </div>
                        <div style="font-weight:800; color:#10B981; font-size:1.15rem;" class="num-mono">{g['progress_pct']}%</div>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-top:10px; font-size:0.85rem;">
                        <span>Saved: <strong class="num-mono">₹{g['current_amount']:,.2f}</strong></span>
                        <span>Target: <strong class="num-mono">₹{g['target_amount']:,.2f}</strong></span>
                    </div>
                    <div style="font-size:0.76rem; color:#64748B; margin-top:4px;">⏳ {eta_str}</div>
                </div>
                """, unsafe_allow_html=True)
                st.progress(min(100.0, g["progress_pct"]) / 100.0)

                ca1, ca2, ca3 = st.columns([1.4, 1.0, 0.7])
                with ca1:
                    add_amt = st.number_input("Add (₹)", min_value=100.0, step=500.0, value=1000.0, key=f"g_amt_{g['id']}", label_visibility="collapsed")
                with ca2:
                    if st.button("+ Contribute", key=f"g_add_{g['id']}", type="primary", width="stretch"):
                        database.contribute_savings_goal(g["id"], user_id, add_amt)
                        st.toast(f"Added ₹{add_amt:,.2f} to {g['name']}!", icon="💎")
                        time.sleep(0.3)
                        st.rerun()
                with ca3:
                    if st.button("🗑️", key=f"g_del_{g['id']}", type="secondary", width="stretch"):
                        database.delete_savings_goal(g["id"], user_id)
                        st.rerun()
