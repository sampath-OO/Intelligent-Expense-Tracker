"""Page 2: Import Statements — Digital PDF & CSV Bank Export Ingestion."""

import os
import time
from datetime import datetime, date
import pandas as pd
import streamlit as st

import database
import pdf_extractor
import ml_engine
from core.config import UPLOAD_FOLDER, SAMPLE_PDF_PATH
from ui.components import render_page_header


def _commit_dataframe(user_id, edited_df, source_label):
    """Normalizes dates and commits edited statement transactions with deduplication."""
    rows = edited_df.to_dict(orient="records")
    for row in rows:
        if isinstance(row.get("date"), (pd.Timestamp, datetime, date)):
            row["date"] = row["date"].strftime("%Y-%m-%d")
    added, duplicates = database.add_transactions_bulk(user_id, rows)
    st.toast(f"Imported {added} {source_label} transaction(s)!", icon="✅")
    st.success(f"✓ Saved **{added}** new transactions to your vault ({duplicates} duplicate(s) automatically skipped).")
    time.sleep(0.7)
    st.rerun()


def render(user_id):
    """Renders the PDF & CSV Statement Import page."""
    render_page_header(
        title="Import Bank Statements",
        subtitle="Extract transactions from digital PDF statements (PhonePe, GPay, SBI, HDFC, ICICI) or CSV exports",
        kicker="DATA INGESTION",
        user_id=user_id,
    )

    tab_pdf, tab_csv = st.tabs(["📄 Digital PDF Statement Parser", "📊 CSV Bank Export Importer"])

    with tab_pdf:
        col_left, col_right = st.columns([1.35, 0.85])
        with col_left:
            st.markdown("##### Upload Digital Statement (PDF)")
            uploaded_pdf = st.file_uploader(
                "Drop or select a PDF statement",
                type=["pdf"],
                help="Supports selectable digital statements (PhonePe, Google Pay, Paytm, SBI, HDFC, ICICI, Axis)",
            )

            if uploaded_pdf is not None:
                save_path = os.path.join(UPLOAD_FOLDER, f"{user_id}_{int(time.time())}_{uploaded_pdf.name}")
                with open(save_path, "wb") as f:
                    f.write(uploaded_pdf.getbuffer())

                with st.spinner("Extracting transactions, counterparties, and smart categories..."):
                    ext = pdf_extractor.extract_from_pdf(save_path)

                if ext.get("success"):
                    tx_list = ext["transactions"]
                    meta = ext.get("metadata", {})
                    st.success(f"✓ Extracted **{len(tx_list)}** transactions successfully!")
                    st.markdown(f"""
                    <div style="padding: 12px 16px; background: #ECFDF5; border: 1px solid #A7F3D0; border-radius: 10px; margin: 10px 0;">
                        <strong>Provider:</strong> {meta.get('provider', 'Digital Bank Statement')} &bull;
                        <strong>Account:</strong> {meta.get('account', 'N/A')} &bull;
                        <strong>Cycle:</strong> {meta.get('period', 'Current Period')}
                    </div>
                    """, unsafe_allow_html=True)

                    st.markdown("##### ✏️ Review & Adjust Before Saving")
                    df_ext = pd.DataFrame(tx_list)
                    df_ext["date"] = pd.to_datetime(df_ext["date"], errors="coerce")

                    edited = st.data_editor(
                        df_ext,
                        column_config={
                            "date": st.column_config.DateColumn("Date", required=True),
                            "description": st.column_config.TextColumn("Description / Payee", required=True),
                            "category": st.column_config.SelectboxColumn("Category", options=database.ALL_CATEGORIES, required=True),
                            "type": st.column_config.SelectboxColumn("Type", options=["expense", "income"], required=True),
                            "amount": st.column_config.NumberColumn("Amount (₹)", min_value=0.01, format="₹%.2f", required=True),
                        },
                        width="stretch",
                        num_rows="dynamic",
                    )

                    if st.button("💾 Confirm & Save PDF Records to Vault", type="primary", width="stretch"):
                        _commit_dataframe(user_id, edited, "PDF")
                else:
                    if ext.get("is_scanned"):
                        st.warning("⚠️ Scanned Image PDF Detected: Please upload a digital PDF statement with selectable text.")
                    else:
                        st.error(f"Extraction failed: {ext.get('message')}")

        with col_right:
            st.markdown("""
            <div class="surface-card">
                <h5 style="margin-top:0; color:#0F172A;">ℹ️ Ingestion Capabilities</h5>
                <ul style="font-size:0.86rem; color:#475569; padding-left:18px; line-height:1.6;">
                    <li><strong>Multi-Bank Support:</strong> PhonePe UPI, GPay, Paytm, SBI, HDFC, ICICI, Axis, and standard tabular bank exports.</li>
                    <li><strong>SHA-256 Deduplication:</strong> Overlapping statements automatically skip already-imported records.</li>
                    <li><strong>Contact & Gift Routing:</strong> Intelligently classifies person transfers and family allowances.</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
            if os.path.exists(SAMPLE_PDF_PATH):
                with open(SAMPLE_PDF_PATH, "rb") as f:
                    pdf_bytes = f.read()
                st.download_button(
                    "📥 Download Sample Statement (PDF)",
                    data=pdf_bytes,
                    file_name="sample_bank_statement.pdf",
                    mime="application/pdf",
                    width="stretch",
                )

    with tab_csv:
        st.markdown("##### Upload Bank or UPI Export (CSV)")
        st.caption("Map any CSV export's columns below and ExpenseAI will auto-categorize every row before saving.")
        uploaded_csv = st.file_uploader("Select CSV File", type=["csv"], key="csv_importer")

        if uploaded_csv is not None:
            try:
                raw_df = pd.read_csv(uploaded_csv)
                if raw_df.empty:
                    st.warning("Uploaded CSV file is empty.")
                    return

                cols = list(raw_df.columns)

                def _guess(candidates):
                    for cand in candidates:
                        for c in cols:
                            if cand in str(c).lower():
                                return c
                    return cols[0]

                m1, m2, m3, m4 = st.columns(4)
                with m1:
                    col_date = st.selectbox("Date Column", cols, index=cols.index(_guess(["date", "time", "dt"])))
                with m2:
                    col_desc = st.selectbox("Description Column", cols, index=cols.index(_guess(["desc", "narration", "merchant", "payee", "particular", "remark"])))
                with m3:
                    col_amt = st.selectbox("Amount Column", cols, index=cols.index(_guess(["amount", "amt", "debit", "value", "inr"])))
                with m4:
                    col_type = st.selectbox("Type Column (Optional)", ["Auto-detect"] + cols)

                curr_date = datetime.now().strftime("%Y-%m-%d")
                parsed_rows = []
                for _, row in raw_df.iterrows():
                    raw_dt = pd.to_datetime(row.get(col_date), errors="coerce")
                    dt_val = raw_dt if pd.notnull(raw_dt) else pd.to_datetime(curr_date)
                    desc_val = str(row.get(col_desc, "Imported Transaction")).strip() or "Transaction"
                    amt_raw = str(row.get(col_amt, "0")).replace(",", "").replace("₹", "").strip()
                    try:
                        num_amt = float(amt_raw)
                    except ValueError:
                        continue
                    if num_amt == 0:
                        continue

                    if col_type != "Auto-detect":
                        raw_t = str(row.get(col_type, "expense")).strip().lower()
                        tx_type = "income" if any(k in raw_t for k in ["cr", "credit", "income", "deposit"]) else "expense"
                    else:
                        tx_type = "income" if (num_amt < 0 and "credit" in str(col_amt).lower()) else "expense"

                    abs_amt = abs(num_amt)
                    parsed_rows.append({
                        "date": dt_val,
                        "description": desc_val,
                        "category": ml_engine.categorize_transaction(desc_val, tx_type),
                        "type": tx_type,
                        "amount": abs_amt,
                    })

                if parsed_rows:
                    df_prev = pd.DataFrame(parsed_rows)
                    edited_csv = st.data_editor(
                        df_prev,
                        column_config={
                            "date": st.column_config.DateColumn("Date", required=True),
                            "description": st.column_config.TextColumn("Description / Payee", required=True),
                            "category": st.column_config.SelectboxColumn("Category", options=database.ALL_CATEGORIES, required=True),
                            "type": st.column_config.SelectboxColumn("Type", options=["expense", "income"], required=True),
                            "amount": st.column_config.NumberColumn("Amount (₹)", min_value=0.01, format="₹%.2f", required=True),
                        },
                        width="stretch",
                        num_rows="dynamic",
                    )
                    if st.button("💾 Confirm & Save CSV Records to Vault", type="primary", width="stretch"):
                        _commit_dataframe(user_id, edited_csv, "CSV")
                else:
                    st.warning("No valid positive amounts found with this column mapping.")
            except Exception as exc:
                st.error(f"Could not parse CSV file: {exc}")
