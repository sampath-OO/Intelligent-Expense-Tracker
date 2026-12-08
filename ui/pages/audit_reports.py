"""Page 7: AI Audit & Reports — Certified PDF Reports, CSV Exports & 30-Day Roadmap."""

import os
from datetime import datetime
import pandas as pd
import streamlit as st

import database
import report_generator
from core.config import get_user_available_months
from ui.components import render_page_header, render_kpi_card, run_financial_audit


def render(user_id, user_name, user_email):
    """Renders the AI Audit Report Center & PDF/CSV Downloads."""
    render_page_header(
        title="AI Audit & Advisory Reports",
        subtitle="Generate official PDF audit statements with embedded charts, 50/30/20 diagnostics, and 30-day recovery plans",
        kicker="REPORTING CENTER",
        user_id=user_id,
    )

    curr_month = datetime.now().strftime("%Y-%m")
    available_months = get_user_available_months(user_id)

    rc1, rc2 = st.columns(2)
    with rc1:
        rep_month = st.selectbox("Audit Month", ["All Time"] + available_months)
    with rc2:
        rep_cat = st.selectbox("Category Filter", ["All Categories"] + database.ALL_CATEGORIES)

    mth_val = "" if rep_month == "All Time" else rep_month
    cat_val = "all" if rep_cat == "All Categories" else rep_cat

    # Download Bar
    st.markdown("##### 📥 Instant Official Exports")
    d1, d2 = st.columns(2)
    with d1:
        pdf_path = report_generator.generate_pdf_report(
            user_id=user_id,
            user_name=user_name,
            user_email=user_email,
            month=mth_val,
            category=cat_val,
        )
        if os.path.exists(pdf_path):
            with open(pdf_path, "rb") as f:
                pdf_bytes = f.read()
            st.download_button(
                label="📑 Download Charted AI Audit Report (PDF)",
                data=pdf_bytes,
                file_name=os.path.basename(pdf_path),
                mime="application/pdf",
                type="primary",
                width="stretch",
            )
    with d2:
        csv_data = report_generator.generate_csv_report(user_id, month=mth_val, category=cat_val)
        st.download_button(
            label="📊 Download Spreadsheet Ledger (CSV)",
            data=csv_data,
            file_name=f"Expense_Ledger_{user_id}_{mth_val or 'all'}_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            width="stretch",
        )

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    # Fetch scoped audit data
    tx_rep = database.get_transactions(user_id, category=cat_val)
    if mth_val:
        tx_rep = [t for t in tx_rep if t["date"].startswith(mth_val)]

    df_rep = pd.DataFrame(tx_rep) if tx_rep else pd.DataFrame()
    bud_util = database.get_budget_utilization(user_id, mth_val or curr_month)
    audit = run_financial_audit(df_rep, bud_util)

    # 1. Scorecard Preview
    st.markdown("##### 🛡️ Executive Health Scorecard")
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        render_kpi_card("Verified Inflow", f"+₹{audit.get('total_income', 0):,.2f}", "Scoped credits", "#10B981")
    with s2:
        render_kpi_card("Total Outflow", f"-₹{audit.get('total_expense', 0):,.2f}", "Scoped debits", "#EF4444")
    with s3:
        bal = audit.get("balance", 0)
        render_kpi_card("Net Retained Capital", f"₹{bal:,.2f}", "Balance", "#2563EB" if bal >= 0 else "#EF4444")
    with s4:
        grade_text = str(audit.get("health_grade", "Grade A")).split("—")[0].strip()
        render_kpi_card("Health Grade", grade_text, "AI rating", "#8B5CF6")

    st.markdown(f"""
    <div class="surface-card" style="margin: 14px 0; background: #F1F5F9;">
        <strong>🤖 AI Executive Diagnosis:</strong> {audit.get('executive_summary', '')}
    </div>
    """, unsafe_allow_html=True)

    # 2. 50/30/20 Breakdown
    st.markdown("##### 1. 50/30/20 Allocation Diagnosis")
    r50 = audit.get("rule_50_30_20", {})
    r1, r2, r3 = st.columns(3)
    with r1:
        render_kpi_card("Essential Needs (50%)", f"₹{r50.get('needs_amount', 0):,.2f}", f"{r50.get('needs_pct', 0):.1f}% • {r50.get('needs_status', 'Optimal')}")
    with r2:
        render_kpi_card("Discretionary Wants (30%)", f"₹{r50.get('wants_amount', 0):,.2f}", f"{r50.get('wants_pct', 0):.1f}% • {r50.get('wants_status', 'Optimal')}")
    with r3:
        render_kpi_card("Net Savings (20%)", f"₹{r50.get('savings_amount', 0):,.2f}", f"{r50.get('savings_pct', 0):.1f}% • {r50.get('savings_status', 'Optimal')}", "#10B981")

    if r50.get("ai_commentary"):
        st.caption(f"💡 **AI Commentary:** {r50['ai_commentary']}")

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # 3. Root-Cause Solutions
    st.markdown("##### 2. Overspending Diagnosis & Actionable Solutions")
    if audit.get("solutions"):
        for sol in audit["solutions"]:
            b_color = "#FECACA" if sol["severity"] == "danger" else "#FDE68A"
            bg_color = "#FFFDFD" if sol["severity"] == "danger" else "#FFFDFA"
            st.markdown(f"""
            <div style="padding: 14px 18px; background: {bg_color}; border: 1px solid {b_color}; border-radius: 12px; margin-bottom: 10px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <strong style="font-size: 0.95rem; color: #0F172A;">{sol['title']}</strong>
                    <span style="font-weight: 800; color: #DC2626; font-size: 0.85rem;">{sol['impact']}</span>
                </div>
                <p style="margin: 6px 0 0 0; font-size: 0.88rem; color: #334155;">{sol['description']}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.success("✓ No budget overruns detected for this audit window.")

    # 4. Micro-Expense Leakage
    st.markdown("##### 3. Micro-Expense Leakage Audit (≤ ₹50)")
    m_leak = audit.get("micro_leakage", {})
    st.markdown(f"""
    <div style="padding: 14px 18px; background: #FEFCE8; border: 1px solid #FEF08A; border-radius: 12px; margin-bottom: 14px;">
        <strong>Identified {m_leak.get('count', 0)} Micro-Payments:</strong> Total of <strong>₹{m_leak.get('total_amount', 0):,.2f}</strong> ({m_leak.get('pct_of_total', 0):.1f}% of expenses).
        <p style="margin: 6px 0 4px 0; font-size: 0.88rem; color: #334155;">{m_leak.get('explanation', '')}</p>
        <p style="margin: 0; font-size: 0.85rem; color: #713F12;"><strong>Prescription:</strong> {m_leak.get('prescription', '')}</p>
    </div>
    """, unsafe_allow_html=True)

    # 5. 30-Day Recovery Roadmap
    st.markdown("##### 4. Prescriptive 30-Day Financial Recovery Roadmap")
    roadmap = audit.get("recovery_roadmap", [])
    if roadmap:
        r_cards = st.columns(4)
        for idx, rm in enumerate(roadmap):
            with r_cards[idx % 4]:
                st.markdown(f"""
                <div style="padding: 16px; background: #F0F9FF; border: 1px solid #BAE6FD; border-radius: 12px; height: 100%;">
                    <div style="font-size: 0.74rem; font-weight: 700; color: #0284C7;">{rm['week'].upper()}</div>
                    <div style="font-weight: 800; font-size: 0.94rem; color: #0C4A6E; margin-top: 4px;">{rm['phase']}</div>
                    <p style="font-size: 0.8rem; color: #334155; margin-top: 6px;">{rm['action']}</p>
                    <div style="font-size: 0.82rem; font-weight: 700; color: #16A34A; margin-top: 8px;">Target: {rm['target_savings']}</div>
                </div>
                """, unsafe_allow_html=True)
