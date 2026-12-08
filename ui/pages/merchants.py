"""Page 4: Merchants & Payees — Concentration Analytics, Recurring Bills & Smart Rules."""

import time
import pandas as pd
import plotly.express as px
import streamlit as st

import database
import ml_engine
from ui.theme import apply_chart_theme
from ui.components import render_page_header, render_kpi_card, render_empty_onboarding


def render(user_id):
    """Renders the Merchants, Payees & Recurring Subscriptions directory."""
    render_page_header(
        title="Merchants & Payees Directory",
        subtitle="Outflow concentration across payees, recurring bills detector, and automated category rules",
        kicker="PAYEE INTELLIGENCE",
        user_id=user_id,
    )

    top_payees = database.get_top_payees(user_id, limit=50)
    if not top_payees:
        render_empty_onboarding(user_id, context_label="No Merchant Activity Recorded Yet")
        return

    all_txs = database.get_transactions(user_id)
    df_all = pd.DataFrame(all_txs) if all_txs else pd.DataFrame()
    recurring = ml_engine.detect_recurring_commitments(df_all)

    df_m = pd.DataFrame(top_payees)
    total_spend = float(df_m["total_amount"].sum())
    total_cnt = int(df_m["tx_count"].sum())
    avg_ticket = (total_spend / total_cnt) if total_cnt > 0 else 0.0
    top_row = df_m.iloc[0]

    # Top KPI Strip
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Unique Merchants", str(len(df_m)), "Active counterparties")
    with k2:
        render_kpi_card("Top Outflow Payee", str(top_row["description"])[:18], f"₹{top_row['total_amount']:,.2f} total", "#EF4444")
    with k3:
        render_kpi_card("Average Ticket", f"₹{avg_ticket:,.2f}", "Mean spend per visit")
    with k4:
        render_kpi_card("Recurring Run-Rate", f"₹{recurring['monthly_total']:,.0f}/mo", f"₹{recurring['annual_total']:,.0f}/year projected", "#2563EB")

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    # Chart & Leaderboard
    c1, c2 = st.columns([1.35, 1.65])
    with c1:
        st.markdown("##### 📊 Top 10 Merchants by Volume")
        top10 = df_m.head(10).sort_values("total_amount", ascending=True)
        fig = px.bar(
            top10,
            x="total_amount",
            y="description",
            orientation="h",
            text="total_amount",
            color="total_amount",
            color_continuous_scale="Blues",
        )
        fig.update_traces(texttemplate="₹%{text:,.0f}", textposition="inside")
        fig.update_layout(xaxis_title="Outflow (₹)", yaxis_title="", coloraxis_showscale=False)
        apply_chart_theme(fig, height=340)
        st.plotly_chart(fig, width="stretch")

    with c2:
        st.markdown("##### 🏢 Concentration Leaderboard")
        disp = df_m[["description", "category", "tx_count", "total_amount"]].copy()
        disp["avg_spend"] = (disp["total_amount"] / disp["tx_count"]).apply(lambda x: f"₹{x:,.2f}")
        disp["total_amount"] = disp["total_amount"].apply(lambda x: f"₹{x:,.2f}")
        disp.columns = ["Merchant / Payee", "Category", "Count", "Total Spend", "Avg Spend"]
        st.dataframe(disp, width="stretch", hide_index=True, height=340)

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    # Recurring Bills & Subscriptions
    st.markdown("##### 🔄 Auto-Detected Recurring Bills & Subscriptions")
    if recurring["items"]:
        df_rec = pd.DataFrame(recurring["items"])
        st.dataframe(
            df_rec[["merchant", "category", "cadence", "occurrences", "monthly_estimate", "annual_estimate", "last_date"]],
            column_config={
                "merchant": "Merchant / Subscription",
                "category": "Category",
                "cadence": "Pattern Type",
                "occurrences": "Count",
                "monthly_estimate": st.column_config.NumberColumn("Monthly Est.", format="₹%.2f"),
                "annual_estimate": st.column_config.NumberColumn("Annualized Impact", format="₹%.2f"),
                "last_date": "Last Billed",
            },
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("Upload multi-month statements to unlock recurring subscription detection.")

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    # Drilldown & Rules Tabs
    d_col1, d_col2 = st.columns([1.2, 1.0])
    with d_col1:
        st.markdown("##### 🔍 Merchant Transaction Drilldown")
        selected_m = st.selectbox("Select Merchant to Inspect", [p["description"] for p in top_payees])
        if selected_m:
            m_txs = database.get_transactions(user_id, search=selected_m)
            if m_txs:
                df_mtx = pd.DataFrame(m_txs)[["date", "description", "category", "type", "amount"]].copy()
                df_mtx["amount"] = df_mtx["amount"].apply(lambda x: f"₹{x:,.2f}")
                st.dataframe(df_mtx, width="stretch", hide_index=True, height=240)

    with d_col2:
        st.markdown("##### ⚙️ Smart Category Automation Rules")
        with st.form("rule_form", clear_on_submit=True):
            r_kw = st.text_input("Payee / Contact Keyword", placeholder="e.g. Varun, Swiggy, Chai Point")
            r_cat = st.selectbox("Auto-Route to Category", database.ALL_CATEGORIES)
            r_reclass = st.checkbox("Reclassify matching past records", value=True)
            if st.form_submit_button("Create Automation Rule", type="primary", width="stretch"):
                if r_kw.strip():
                    _, msg = database.save_category_rule(user_id, r_kw.strip(), r_cat, reclassify_existing=r_reclass)
                    st.toast(msg, icon="⚙️")
                    time.sleep(0.3)
                    st.rerun()

        rules = database.get_category_rules(user_id)
        if rules:
            for r in rules:
                rc1, rc2 = st.columns([3.2, 1.0])
                with rc1:
                    st.markdown(f"**{r['keyword']}** &rarr; `{r['category']}`")
                with rc2:
                    if st.button("Remove", key=f"del_rule_{r['id']}", type="secondary", width="stretch"):
                        database.delete_category_rule(r["id"], user_id)
                        st.rerun()
