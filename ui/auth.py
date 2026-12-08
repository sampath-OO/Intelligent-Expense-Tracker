"""Authentication screen (Sign In, Create Account, and Instant Sandbox Portfolio)."""

import time
import streamlit as st
import database
from core.config import seed_demo_portfolio


def render_auth_screen(on_login):
    """Renders the centered Fintech login, registration, and 1-click demo portal."""
    _, auth_col, _ = st.columns([0.9, 1.4, 0.9])
    with auth_col:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align: center; margin-bottom: 24px;">
            <div style="display: inline-flex; align-items: center; justify-content: center; width: 58px; height: 58px; background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: white; border-radius: 16px; font-size: 26px; font-weight: 800; margin-bottom: 12px; box-shadow: 0 8px 20px rgba(37, 99, 235, 0.25);">
                ₹
            </div>
            <h1 style="margin: 0; font-size: 1.9rem; font-weight: 800; color: #0F172A; letter-spacing: -0.6px;">ExpenseAI</h1>
            <p style="color: #64748B; font-size: 0.92rem; margin-top: 4px;">Autonomous Personal Wealth & Spending Intelligence</p>
        </div>
        """, unsafe_allow_html=True)

        tab_login, tab_register, tab_guest = st.tabs(["🔐 Sign In", "✨ Create Account", "⚡ Instant Demo"])

        with tab_login:
            with st.form("login_form"):
                l_email = st.text_input("Email Address", placeholder="e.g. you@example.com").strip().lower()
                l_pass = st.text_input("Password", type="password", placeholder="Enter your password")
                l_submit = st.form_submit_button("Sign In to Financial Vault", type="primary", width="stretch")

                if l_submit:
                    if not l_email or not l_pass:
                        st.error("Please enter both email and password.")
                    else:
                        user = database.verify_user(l_email, l_pass)
                        if user:
                            on_login(user)
                            st.success(f"Welcome back, {user['name']}!")
                            time.sleep(0.3)
                            st.rerun()
                        else:
                            st.error("Invalid email or password.")

        with tab_register:
            with st.form("register_form"):
                r_name = st.text_input("Full Name", placeholder="e.g. Aarav Sharma")
                r_email = st.text_input("Email Address", placeholder="e.g. aarav@example.com").strip().lower()
                r_pass = st.text_input("Password (minimum 4 characters)", type="password")
                r_submit = st.form_submit_button("Create Financial Vault", type="primary", width="stretch")

                if r_submit:
                    if not r_name.strip() or not r_email or not r_pass:
                        st.error("All fields are required.")
                    elif len(r_pass) < 4:
                        st.error("Password must be at least 4 characters long.")
                    else:
                        new_user = database.create_user(r_name.strip(), r_email, r_pass)
                        if new_user:
                            on_login(new_user)
                            st.success(f"Account registered! Welcome, {new_user['name']}!")
                            time.sleep(0.3)
                            st.rerun()
                        else:
                            st.error("An account with this email address already exists.")

        with tab_guest:
            st.markdown("""
            <div style="padding: 16px; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; margin-bottom: 14px;">
                <strong style="color: #0F172A;">One-Click Interactive Sandbox</strong>
                <p style="margin: 6px 0 0 0; font-size: 0.88rem; color: #475569; line-height: 1.5;">
                    Explore the complete suite pre-loaded with multi-month bank statement transactions, budget guardrails, savings targets, and ML insights—no setup needed.
                </p>
            </div>
            """, unsafe_allow_html=True)
            if st.button("🚀 Launch Executive Demo Portfolio", type="primary", width="stretch"):
                demo_email = "demo_executive@expenseai.local"
                demo_user = database.get_user_by_email(demo_email)
                if not demo_user:
                    demo_user = database.create_user("Executive Portfolio", demo_email, "demo1234")
                    if demo_user:
                        seed_demo_portfolio(demo_user["id"])
                if demo_user:
                    on_login(demo_user)
                    st.rerun()

        st.markdown("""
        <div style="margin-top: 20px; padding: 12px 16px; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px; font-size: 0.8rem; color: #475569; text-align: center;">
            🔒 <strong>On-Device Privacy:</strong> Passwords hashed with PBKDF2 &bull; All ML analytics run locally in SQLite.
        </div>
        """, unsafe_allow_html=True)
