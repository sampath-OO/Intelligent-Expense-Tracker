"""Unified Fintech Design System, CSS injection, and Plotly chart styling."""

import streamlit as st

PALETTE = {
    "primary": "#2563EB",
    "primary_dark": "#1E3A8A",
    "emerald": "#10B981",
    "rose": "#EF4444",
    "amber": "#F59E0B",
    "violet": "#8B5CF6",
    "slate_dark": "#0F172A",
    "slate_muted": "#64748B",
    "border": "#E2E8F0",
    "surface": "#FFFFFF",
    "canvas": "#F8FAFC",
}


def inject_theme():
    """Applies the tier-1 fintech stylesheet across the Streamlit shell."""
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }

        .stApp {
            background-color: #F8FAFC;
        }

        .main .block-container {
            padding-top: 1.5rem;
            padding-bottom: 3rem;
            max-width: 1260px;
        }

        /* Sidebar Shell & Executive Pill Nav */
        [data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E2E8F0;
        }
        [data-testid="stSidebar"] .stButton > button {
            justify-content: flex-start !important;
            text-align: left !important;
            padding: 0.5rem 0.85rem !important;
            border-radius: 10px !important;
            font-size: 0.88rem !important;
            transition: all 0.15s ease !important;
        }
        [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
            background-color: transparent !important;
            border: 1px solid transparent !important;
            color: #334155 !important;
            font-weight: 600 !important;
        }
        [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
            background-color: #F1F5F9 !important;
            color: #0F172A !important;
        }
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background-color: #EFF6FF !important;
            border: 1px solid #BFDBFE !important;
            border-left: 4px solid #2563EB !important;
            color: #1D4ED8 !important;
            font-weight: 700 !important;
            box-shadow: 0 1px 2px rgba(37, 99, 235, 0.08) !important;
        }
        .sidebar-group-title {
            font-size: 0.67rem;
            font-weight: 800;
            color: #94A3B8;
            letter-spacing: 0.9px;
            text-transform: uppercase;
            margin: 12px 0 6px 6px;
        }

        /* Metric Cards */
        .metric-box {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            transition: transform 0.16s ease, box-shadow 0.16s ease;
        }
        .metric-box:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.07);
        }
        .metric-label {
            font-size: 0.72rem;
            font-weight: 700;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.55px;
        }
        .metric-value {
            font-size: 1.42rem;
            font-weight: 800;
            margin-top: 5px;
            font-family: 'JetBrains Mono', monospace;
            letter-spacing: -0.3px;
        }
        .metric-sub {
            font-size: 0.74rem;
            color: #94A3B8;
            margin-top: 4px;
        }

        /* Hero Health Banner */
        .health-banner {
            background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 65%, #2563EB 100%);
            color: #FFFFFF;
            padding: 22px 26px;
            border-radius: 16px;
            box-shadow: 0 8px 24px rgba(30, 58, 138, 0.18);
            margin-bottom: 20px;
        }

        /* Forecast Card */
        .forecast-card {
            background: linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%);
            border: 1px solid #BFDBFE;
            border-radius: 14px;
            padding: 16px 20px;
            margin-bottom: 20px;
        }

        /* Elevated Surface Card */
        .surface-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 18px 20px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
        }

        /* Onboarding Hero */
        .onboarding-card {
            background: linear-gradient(135deg, #FFFFFF 0%, #F8FAFC 100%);
            border: 1px dashed #93C5FD;
            border-radius: 16px;
            padding: 36px 28px;
            text-align: center;
            margin: 16px 0;
        }

        /* Status Pulse Beacon */
        .pulse-beacon {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: #10B981;
            box-shadow: 0 0 0 rgba(16, 185, 129, 0.4);
            animation: pulse 2s infinite;
            margin-right: 6px;
        }
        @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.6); }
            70% { box-shadow: 0 0 0 8px rgba(16, 185, 129, 0); }
            100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
        }

        .num-mono {
            font-family: 'JetBrains Mono', monospace;
        }

        /* Tabs Styling */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            border-bottom: 1px solid #E2E8F0;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 8px 8px 0 0;
            padding: 8px 16px;
            font-weight: 600;
        }

        /* Primary Button */
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {
            background-color: #2563EB;
            border-color: #2563EB;
            font-weight: 600;
            border-radius: 10px;
        }
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {
            background-color: #1D4ED8;
            border-color: #1D4ED8;
        }
        .stButton > button[kind="secondary"] {
            border-radius: 10px;
            font-weight: 600;
        }
    </style>
    """, unsafe_allow_html=True)


def apply_chart_theme(fig, height=295):
    """Applies clean uniform typography, gridlines, and transparent background to Plotly charts."""
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=12, t=18, b=16),
        font=dict(family="Plus Jakarta Sans, sans-serif", color="#334155", size=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False, zeroline=False),
        yaxis=dict(gridcolor="#F1F5F9", zeroline=False),
        hoverlabel=dict(bgcolor="#0F172A", font_color="#FFFFFF", font_size=12),
    )
    return fig
