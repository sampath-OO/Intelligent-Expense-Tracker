"""Page 3: Transaction Ledger — Master Records, Search, Date Filters & Inline Edit."""

import time
from datetime import datetime, date
import pandas as pd
import streamlit as st

import database
from ui.components import render_page_header, render_empty_onboarding


def render(user_id):
    """Renders the interactive transaction ledger page."""
    render_page_header(
        title="Transaction Ledger",
        subtitle="Search, filter by date or category, record entries, edit inline, and manage your vault",
        kicker="MASTER VAULT",
        user_id=user_id,
    )

    all_records = database.get_transactions(user_id)
    if not all_records:
        render_empty_onboarding(user_id, context_label="Your Transaction Vault Is Empty")
        return

    # Manual Entry Form
    with st.expander("➕ Record New Transaction Manually", expanded=False):
        with st.form("manual_tx_form", clear_on_submit=True):
            tc1, tc2, tc3 = st.columns(3)
            with tc1:
                m_date = st.date_input("Date", value=datetime.now())
                m_type = st.selectbox("Type", ["expense", "income"])
            with tc2:
                m_desc = st.text_input("Description / Payee", placeholder="e.g. Swiggy, Amazon, Metro")
                m_cat = st.selectbox("Category", database.ALL_CATEGORIES)
            with tc3:
                m_amt = st.number_input("Amount (₹)", min_value=0.01, step=50.0, value=100.0, format="%.2f")
                st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
                save_manual = st.form_submit_button("Record Transaction", type="primary", width="stretch")

            if save_manual:
                if not m_desc.strip():
                    st.error("Please enter a valid description or payee.")
                else:
                    ok, msg = database.add_transaction(
                        user_id, m_date.strftime("%Y-%m-%d"), m_desc.strip(), m_cat, m_type, m_amt
                    )
                    if ok:
                        st.toast("Transaction saved!", icon="✅")
                        st.rerun()
                    else:
                        st.warning(msg)

    # Filter Toolbar
    fc1, fc2, fc3, fc4 = st.columns([2.2, 1.3, 1.1, 0.9])
    with fc1:
        search_kw = st.text_input("🔍 Search Payee / Keyword", placeholder="Type merchant, contact, or category...").strip()
    with fc2:
        cat_filter = st.selectbox("Category", ["All Categories"] + database.ALL_CATEGORIES)
    with fc3:
        type_filter = st.selectbox("Type", ["All Types", "Expense Only", "Income Only"])
    with fc4:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        use_date_filter = st.checkbox("Date Range", value=False)

    start_d_str = ""
    end_d_str = ""
    if use_date_filter:
        d1, d2 = st.columns(2)
        with d1:
            start_d_str = st.date_input("From Date", value=date(datetime.now().year, 1, 1)).strftime("%Y-%m-%d")
        with d2:
            end_d_str = st.date_input("To Date", value=datetime.now()).strftime("%Y-%m-%d")

    tx_type_param = "expense" if type_filter == "Expense Only" else ("income" if type_filter == "Income Only" else "all")
    cat_param = "all" if cat_filter == "All Categories" else cat_filter

    txs = database.get_transactions(
        user_id,
        category=cat_param,
        tx_type=tx_type_param,
        start_date=start_d_str,
        end_date=end_d_str,
        search=search_kw,
    )

    st.markdown(f"**Showing {len(txs)} Record(s)** &nbsp;<span style='color:#64748B; font-size:0.84rem;'>&bull; Click any cell to edit inline, then click Save Inline Edits</span>", unsafe_allow_html=True)

    if txs:
        df_tx = pd.DataFrame(txs)[["id", "date", "description", "category", "type", "amount"]].copy()
        df_tx["date"] = pd.to_datetime(df_tx["date"], errors="coerce")

        edited_ledger = st.data_editor(
            df_tx,
            column_config={
                "id": st.column_config.NumberColumn("ID", disabled=True, width="small"),
                "date": st.column_config.DateColumn("Date", required=True, width="medium"),
                "description": st.column_config.TextColumn("Description / Payee", required=True),
                "category": st.column_config.SelectboxColumn("Category", options=database.ALL_CATEGORIES, required=True),
                "type": st.column_config.SelectboxColumn("Type", options=["expense", "income"], required=True),
                "amount": st.column_config.NumberColumn("Amount (₹)", min_value=0.01, format="₹%.2f", required=True),
            },
            width="stretch",
            hide_index=True,
            key="ledger_inline_editor",
        )

        btn_c1, _ = st.columns([1.2, 2.8])
        with btn_c1:
            if st.button("💾 Save Inline Edits", type="primary", width="stretch"):
                rows_to_save = edited_ledger.to_dict(orient="records")
                for r in rows_to_save:
                    if isinstance(r.get("date"), (pd.Timestamp, datetime, date)):
                        r["date"] = r["date"].strftime("%Y-%m-%d")
                cnt = database.bulk_update_transactions(user_id, rows_to_save)
                st.toast(f"Updated {cnt} transaction(s)!", icon="✅")
                time.sleep(0.3)
                st.rerun()

        with st.expander("🗑️ Remove a Transaction"):
            tx_label_map = {
                f"#{t['id']} | {t['date']} | {t['description']} (₹{t['amount']:,.2f})": t["id"]
                for t in txs
            }
            sel_label = st.selectbox("Select Transaction to Delete", list(tx_label_map.keys()))
            if st.button("Permanently Delete Selected", type="secondary"):
                target_id = tx_label_map[sel_label]
                if database.delete_transaction(target_id, user_id):
                    st.toast(f"Deleted transaction #{target_id}", icon="🗑️")
                    time.sleep(0.3)
                    st.rerun()
                else:
                    st.error("Transaction not found or unauthorized.")
    else:
        st.info("No transactions match the selected filter criteria.")
