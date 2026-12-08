"""Page 6: AI Insights & Copilot — Chat Q&A, Day-of-Week Habits & Isolation Forest ML."""

from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st

import database
import ml_engine
from ui.theme import apply_chart_theme
from ui.components import render_page_header, render_kpi_card, render_empty_onboarding


def render(user_id):
    """Renders the AI Financial Insights & Conversational Wealth Copilot."""
    render_page_header(
        title="AI Insights & Wealth Copilot",
        subtitle="Ask natural-language questions, inspect day-of-week habits, and catch ML statistical anomalies",
        kicker="ON-DEVICE INTELLIGENCE",
        user_id=user_id,
    )

    all_txs = database.get_transactions(user_id)
    if not all_txs:
        render_empty_onboarding(user_id, context_label="Import Data to Activate ML & AI Copilot")
        return

    curr_month = datetime.now().strftime("%Y-%m")
    df = pd.DataFrame(all_txs)
    bud_util = database.get_budget_utilization(user_id, curr_month)
    goals = database.get_savings_goals(user_id)

    patterns = ml_engine.analyze_spending_patterns(df)
    unusual = ml_engine.detect_unusual_transactions(df)
    comparison = ml_engine.compare_monthly_spending(df)
    dow_profile = ml_engine.compute_day_of_week_profile(df)

    # 1. Interactive AI Wealth Copilot (Chat UI)
    st.markdown("##### 🤖 AI Wealth Copilot (On-Device Financial Q&A)")
    st.caption("Ask anything about your spending, budgets, affordability, or recurring bills—powered locally on your SQLite data.")

    q_chips = [
        "What is my month-end forecast?",
        "Where is my money leaking?",
        "Can I afford ₹5000?",
        "Show recurring subscriptions",
        "What is my top merchant?",
    ]
    chip_cols = st.columns(len(q_chips))
    chosen_chip = None
    for idx, ch_txt in enumerate(q_chips):
        with chip_cols[idx]:
            if st.button(ch_txt, key=f"copilot_chip_{idx}", width="stretch"):
                chosen_chip = ch_txt

    with st.form("copilot_chat_form", clear_on_submit=True):
        qc1, qc2, qc3 = st.columns([4.2, 1.0, 0.8])
        with qc1:
            user_query = st.text_input(
                "Ask Copilot",
                placeholder="e.g. How much did I spend on Food & Dining? / Can I afford ₹3,500? / Show anomalies",
                label_visibility="collapsed",
            )
        with qc2:
            ask_btn = st.form_submit_button("Ask AI", type="primary", width="stretch")
        with qc3:
            clear_btn = st.form_submit_button("Clear", type="secondary", width="stretch")

    if clear_btn:
        st.session_state.copilot_history = []

    active_q = chosen_chip or (user_query.strip() if ask_btn and user_query.strip() else None)
    if active_q:
        ans = ml_engine.answer_financial_query(active_q, df, budget_utilization=bud_util, savings_goals=goals)
        st.session_state.copilot_history.insert(0, {"q": active_q, "a": ans})

    if st.session_state.copilot_history:
        for chat in st.session_state.copilot_history[:4]:
            with st.chat_message("user"):
                st.write(chat["q"])
            with st.chat_message("assistant"):
                st.markdown(chat["a"])
    else:
        with st.chat_message("assistant"):
            st.markdown("Hi! Click any quick prompt above or type a question like **'Can I afford ₹4,000?'** or **'Where is my money leaking?'**.")

    st.markdown("---")

    # 2. Behavioral Pattern Decomposition
    st.markdown("##### 📈 Weekly Spending Rhythm & Decomposition")
    p1, p2, p3, p4 = st.columns(4)
    with p1:
        render_kpi_card("Avg / Transaction", f"₹{patterns.get('avg_per_tx', 0):,.2f}", "Mean debit ticket")
    with p2:
        render_kpi_card("Daily Burn Rate", f"₹{patterns.get('daily_avg', 0):,.2f}", f"Across {patterns.get('days_active', 1)} days")
    with p3:
        render_kpi_card("Peak Spend Day", str(patterns.get("top_spending_day", "N/A")), "Highest weekly outflow")
    with p4:
        render_kpi_card("Micro-Taps (≤ ₹50)", f"{patterns.get('micro_count', 0)} Taps", f"₹{patterns.get('micro_total', 0):,.2f} total", "#F59E0B")

    if dow_profile:
        dow_df = pd.DataFrame(dow_profile)
        fig_dow = px.bar(
            dow_df, x="day", y="total", text="total",
            color="total", color_continuous_scale="Purples",
        )
        fig_dow.update_traces(texttemplate="₹%{text:,.0f}", textposition="outside")
        fig_dow.update_layout(xaxis_title="", yaxis_title="Total Spend (₹)", coloraxis_showscale=False)
        apply_chart_theme(fig_dow, height=270)
        st.plotly_chart(fig_dow, width="stretch")

    # Weekend vs Weekday dynamic
    exp_df = df[df["type"] == "expense"].copy()
    if not exp_df.empty:
        exp_df["dt"] = pd.to_datetime(exp_df["date"], errors="coerce")
        exp_df["is_weekend"] = exp_df["dt"].dt.dayofweek >= 5
        w_end = exp_df[exp_df["is_weekend"]]["amount"].mean() if not exp_df[exp_df["is_weekend"]].empty else 0.0
        w_day = exp_df[~exp_df["is_weekend"]]["amount"].mean() if not exp_df[~exp_df["is_weekend"]].empty else 0.0
        surge = ((w_end - w_day) / w_day * 100) if w_day > 0 else 0.0
        st.markdown(f"""
        <div class="surface-card" style="margin-bottom: 16px;">
            🗓️ <strong>Weekend vs Weekday Ticket Size:</strong> Weekend average is <strong>₹{w_end:,.2f}</strong> vs weekday average of <strong>₹{w_day:,.2f}</strong> ({'+' if surge > 0 else ''}{surge:.1f}% weekend differential).
        </div>
        """, unsafe_allow_html=True)

    # 3. Isolation Forest Anomaly Detection
    st.markdown("##### 🔍 Unusual Transactions (Isolation Forest ML)")
    st.caption("Unsupervised statistical outliers detected by scikit-learn Isolation Forest—highlighted for awareness, not confirmed fraud.")
    if unusual:
        df_u = pd.DataFrame(unusual)
        st.dataframe(
            df_u[["date", "description", "category", "amount", "reason"]],
            column_config={
                "date": "Date",
                "description": "Description",
                "category": "Category",
                "amount": st.column_config.NumberColumn("Amount", format="₹%.2f"),
                "reason": "Statistical Reason",
            },
            width="stretch",
            hide_index=True,
        )
    else:
        st.success("✓ No abnormal statistical outliers detected in your expense history.")

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # 4. Month-over-Month Trajectory
    st.markdown("##### 📅 Month-over-Month Trajectory")
    if comparison.get("has_comparison"):
        m1, m2, m3 = st.columns(3)
        with m1:
            st.metric(f"Previous ({comparison['prev_month']})", f"₹{comparison['prev_total']:,.2f}")
        with m2:
            st.metric(f"Latest ({comparison['latest_month']})", f"₹{comparison.get('latest_total', comparison.get('curr_total', 0)):,.2f}")
        with m3:
            st.metric("Net Shift", f"₹{comparison.get('diff_amount', 0):,.2f}", f"{comparison.get('percent_change', 0):+.1f}%", delta_color="inverse")

        changes = comparison.get("category_comparison") or comparison.get("category_changes")
        if changes:
            df_c = pd.DataFrame(changes)
            st.dataframe(
                df_c[["category", "previous", "current", "difference", "percent_change"]],
                column_config={
                    "category": "Category",
                    "previous": st.column_config.NumberColumn("Previous (₹)", format="₹%.2f"),
                    "current": st.column_config.NumberColumn("Latest (₹)", format="₹%.2f"),
                    "difference": st.column_config.NumberColumn("Variance (₹)", format="₹%.2f"),
                    "percent_change": st.column_config.NumberColumn("Shift %", format="%.1f%%"),
                },
                width="stretch",
                hide_index=True,
            )
    else:
        st.info(comparison.get("message", "Add transactions across 2+ distinct months to unlock comparative analysis."))
