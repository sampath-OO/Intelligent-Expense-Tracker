"""Centralized configuration, paths, and shared domain helpers."""

import os
from datetime import datetime
import database
import pdf_extractor
import sample_generator

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
REPORTS_FOLDER = os.path.join(BASE_DIR, "reports")
SAMPLE_PDF_PATH = os.path.join(BASE_DIR, "sample_bank_statement.pdf")

NAV_PAGES = [
    "📊 Financial Overview",
    "📥 Import Statements",
    "📑 Transaction Ledger",
    "🏢 Merchants & Payees",
    "🎯 Budgets & Savings Goals",
    "🧠 AI Insights & Copilot",
    "📄 AI Audit & Reports",
]

NAV_GROUPS = [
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


def ensure_environment():
    """Ensures workspace directories, SQLite schema, and sample PDF exist."""
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(REPORTS_FOLDER, exist_ok=True)
    database.init_db()
    if not os.path.exists(SAMPLE_PDF_PATH):
        try:
            sample_generator.generate_sample_pdf(SAMPLE_PDF_PATH)
        except Exception as exc:
            print("Sample PDF generation error:", exc)


def get_user_available_months(user_id):
    """Returns sorted descending list of YYYY-MM strings from user ledger + recent months."""
    curr_month = datetime.now().strftime("%Y-%m")
    txs = database.get_transactions(user_id)
    months = {curr_month, "2026-11", "2026-10", "2026-09"}
    for tx in txs:
        dt = str(tx.get("date", ""))
        if len(dt) >= 7:
            months.add(dt[:7])
    return sorted(months, reverse=True)


def seed_demo_portfolio(user_id):
    """Loads realistic sample statement records, budgets, and a starter savings goal for a user."""
    if not os.path.exists(SAMPLE_PDF_PATH):
        sample_generator.generate_sample_pdf(SAMPLE_PDF_PATH)
    ext = pdf_extractor.extract_from_pdf(SAMPLE_PDF_PATH)
    added = 0
    if ext.get("success") and ext.get("transactions"):
        added, _ = database.add_transactions_bulk(user_id, ext["transactions"])
        curr_mth = datetime.now().strftime("%Y-%m")
        database.set_budget(user_id, "Food & Dining", curr_mth, 6000.0)
        database.set_budget(user_id, "Shopping & Retail", curr_mth, 5000.0)
        database.set_budget(user_id, "Bills & Utilities", curr_mth, 8000.0)
        database.set_budget(user_id, "Travel & Transport", curr_mth, 4000.0)
        if not database.get_savings_goals(user_id):
            database.create_savings_goal(
                user_id,
                "Emergency Liquidity Reserve",
                100000.0,
                35000.0,
                deadline="2027-06-30",
                category="Safety Net",
            )
    return added
