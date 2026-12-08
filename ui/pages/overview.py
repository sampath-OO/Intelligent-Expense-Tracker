"""Page 1: Financial Overview — High-level cash flow, forecast, and liquidity KPIs."""

from datetime import datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import database
import ml_engine
from core.config import get_user_available_months
from ui.theme import PALETTE, apply_chart_theme
from ui.components import render_page_header, render_kpi_card, render_empty_onboarding, run_financial_audit


def render(user_id):
    """Renders the executive financial overview dashboard."""
    render_page_header(
        title="Financial Overview",
        subtitle="High-level cash flow velocity, category distribution, and projected month-end burn",
        kicker="COMMAND CENTER",
        user_id=user_id,
    )

    tx_all = database.get_transactions(user_id)
    if not tx_all:
        render_empty_onboarding(user_id)
        return

    curr_month = datetime.now().strftime("%Y-%m")
    available_months = get_user_available_months(user_id)

    ctrl_l, ctrl_r = st.columns([2.6, 1.0])
    with ctrl_l:
        st.caption("Showing consolidated executive metrics across selected window")
    with ctrl_r:
        ov_period = st.selectbox("Audit Window", ["All Time"] + available_months, label_visibility="collapsed")

    mth_filter = None if ov_period == "All Time" else ov_period
    eval_mth = mth_filter or curr_month

    summary = database.get_dashboard_summary(user_id, month=mth_filter)
    budget_data = database.get_budget_utilization(user_id, eval_mth)
    tx_filtered = [t for t in tx_all if t["date"].startswith(mth_filter)] if mth_filter else tx_all

    df_scope = pd.DataFrame(tx_filtered) if tx_filtered else pd.DataFrame()
    df_all = pd.DataFrame(tx_all)

    overspend_analysis = run_financial_audit(df_scope, budget_data)
    patterns = ml_engine.analyze_spending_patterns(df_scope)
    forecast = ml_engine.forecast_month_end(df_all, target_month=eval_mth, budget_utilization=budget_data)

    # Hero Financial Health Grade Banner
    burn_info = f"₹{patterns['daily_avg']:,.2f}/day" if patterns.get("has_data") else "N/A"
    peak_day = patterns.get("top_spending_day", "N/A") if patterns.get("has_data") else "N/A"
    status_icon = "⚠️" if overspend_analysis["has_overspending"] else "✓"
    status_note = (
        "Budget overruns detected. Open AI Audit & Reports for root-cause recovery plan."
        if overspend_analysis["has_overspending"]
        else "Optimal financial discipline: Spending remains aligned with healthy benchmarks."
    )

    st.markdown(f"""
    <div class="health-banner">
        <div style="display:flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px;">
            <div>
                <span style="font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.9px; opacity: 0.85; font-weight: 700;">AI FINANCIAL HEALTH RATING</span>
                <div style="font-size: 1.45rem; font-weight: 800; margin-top: 4px;">{overspend_analysis['health_grade']}</div>
                <div style="font-size: 0.86rem; opacity: 0.92; margin-top: 4px;">{status_icon} {status_note}</div>
            </div>
            <div style="display: flex; gap: 22px; align-items: center;">
                <div>
                    <div style="font-size: 0.72rem; opacity: 0.8; text-transform: uppercase; font-weight: 700;">Daily Burn Rate</div>
                    <div style="font-size: 1.25rem; font-weight: 800;" class="num-mono">{burn_info}</div>
                </div>
                <div style="height: 36px; width: 1px; background: rgba(255,255,255,0.25);"></div>
                <div>
                    <div style="font-size: 0.72rem; opacity: 0.8; text-transform: uppercase; font-weight: 700;">Peak Outflow Day</div>
                    <div style="font-size: 1.25rem; font-weight: 800;">{peak_day}</div>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 5 Core KPI Cards
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card("Total Income", f"+₹{summary['total_income']:,.2f}", "Verified credits", PALETTE["emerald"])
    with c2:
        render_kpi_card("Total Expenses", f"-₹{summary['total_expense']:,.2f}", f"{len(summary['category_breakdown'])} Categories", PALETTE["rose"])
    with c3:
        bal_color = PALETTE["primary"] if summary["balance"] >= 0 else PALETTE["rose"]
        render_kpi_card("Net Balance", f"₹{summary['balance']:,.2f}", "Liquid retained capital", bal_color)
    with c4:
        rate = f"{(summary['balance'] / summary['total_income'] * 100):.1f}%" if summary["total_income"] > 0 else "0.0%"
        render_kpi_card("Savings Velocity", f"₹{summary['monthly_savings']:,.2f}", f"{rate} Savings Rate", PALETTE["violet"])
    with c5:
        render_kpi_card("Ledger Volume", str(summary["total_transactions"]), "Recorded entries", PALETTE["slate_dark"])

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # Predictive Month-End Projection Banner
    if forecast.get("has_forecast"):
        warns = forecast.get("breach_warnings", [])
        warn_html = ""
        if warns:
            cat_names = ", ".join([f"{w['category']} (+₹{w['projected_overrun']:,.0f} est. over)" for w in warns[:3]])
            warn_html = f"<div style='margin-top:8px; font-size:0.82rem; color:#B91C1C; font-weight:600;'>⚠️ Early Pace Warning: On current trajectory, {cat_names}.</div>"
        st.markdown(f"""
        <div class="forecast-card">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
                <div>
                    <span style="font-size:0.74rem; font-weight:800; color:#1D4ED8; text-transform:uppercase; letter-spacing:0.6px;">🔮 Predictive Month-End Forecast ({forecast['target_month']})</span>
                    <div style="font-size:0.9rem; color:#1E293B; margin-top:4px;">
                        Elapsed: <strong>Day {forecast['elapsed_days']} of {forecast['total_days']}</strong> &bull;
                        Spent So Far: <strong class="num-mono">₹{forecast['current_spend']:,.2f}</strong> &bull;
                        Pace: <strong class="num-mono">₹{forecast['daily_burn_rate']:,.2f}/day</strong>
                    </div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:0.72rem; font-weight:700; color:#64748B; text-transform:uppercase;">Projected Month-End Outflow</div>
                    <div style="font-size:1.38rem; font-weight:800; color:#1E3A8A;" class="num-mono">₹{forecast['projected_spend']:,.2f}</div>
                </div>
            </div>
            {warn_html}
        </div>
        """, unsafe_allow_html=True)

    # Primary Analytical Charts
    ch1, ch2 = st.columns([1.55, 1.25])
    with ch1:
        st.markdown("##### 📈 Cash Flow Trajectory")
        if summary["monthly_trend"]:
            m_df = pd.DataFrame(summary["monthly_trend"])
            fig = go.Figure()
            fig.add_trace(go.Bar(x=m_df["month"], y=m_df["income"], name="Income (₹)", marker_color=PALETTE["emerald"]))
            fig.add_trace(go.Bar(x=m_df["month"], y=m_df["expense"], name="Expenses (₹)", marker_color=PALETTE["primary"]))
            fig.update_layout(barmode="group", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
            apply_chart_theme(fig, height=300)
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("No monthly timeline available yet.")

    with ch2:
        st.markdown("##### 🍩 Category Outflow Share")
        if summary["category_breakdown"]:
            c_df = pd.DataFrame(summary["category_breakdown"])
            fig_pie = px.pie(
                c_df, values="total", names="category", hole=0.66,
                color_discrete_sequence=px.colors.qualitative.Bold,
            )
            fig_pie.update_layout(legend=dict(orientation="h", yanchor="bottom", y=-0.22))
            apply_chart_theme(fig_pie, height=300)
            st.plotly_chart(fig_pie, width="stretch")
        else:
            st.info("No expense category breakdown yet.")

    # Cash Flow Vitality Multipliers
    st.markdown("##### 🛡️ Cash Flow Vitality & Liquidity Ratios")
    v1, v2, v3 = st.columns(3)
    coverage = (summary["total_income"] / summary["total_expense"]) if summary["total_expense"] > 0 else 0.0
    ret_rate = ((summary["balance"] / summary["total_income"]) * 100) if summary["total_income"] > 0 else 0.0
    avg_tx = (summary["total_expense"] / summary["total_transactions"]) if summary["total_transactions"] > 0 else 0.0

    with v1:
        cov_col = PALETTE["emerald"] if coverage >= 1.2 else (PALETTE["amber"] if coverage >= 1.0 else PALETTE["rose"])
        render_kpi_card("Inflow / Outflow Coverage", f"{coverage:.2f}x", "Healthy surplus buffer" if coverage >= 1.2 else "Monitor burn pace", cov_col)
    with v2:
        ret_col = PALETTE["emerald"] if ret_rate >= 20 else PALETTE["amber"]
        render_kpi_card("Liquid Capital Retention", f"{ret_rate:.1f}%", "Benchmark target: ≥ 20%", ret_col)
    with v3:
        render_kpi_card("Avg Outflow / Entry", f"₹{avg_tx:,.2f}", "Mean spend across ledger", PALETTE["slate_dark"])
