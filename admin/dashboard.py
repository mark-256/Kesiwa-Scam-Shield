import requests
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Kesiwa Admin Dashboard",
    page_icon=":shield:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .metric-card {
        background: #ffffff;
        border-radius: 12px;
        padding: 18px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.08);
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #667eea;
    }
    .alert-box {
        border-left: 6px solid #ff4d4f;
        padding: 12px 16px;
        border-radius: 8px;
        background: #fff1f0;
        margin: 8px 0;
    }
</style>
""",
    unsafe_allow_html=True,
)

API_URL = st.sidebar.text_input("API base URL", "http://localhost:8000/api/v1")

st.title("Kesiwa Admin Dashboard")
st.markdown("Real-time scam intelligence for Kenya")

with st.sidebar:
    st.header("Filters")
    view_type = st.selectbox("View", ["Overview", "Scam Reports", "Analytics", "Settings"])
    time_range = st.selectbox("Time Range", ["Today", "Last 7 Days", "Last 30 Days", "All Time"])
    if st.button("Refresh Data"):
        st.cache_data.clear()

@st.cache_data(ttl=60)
def fetch_stats(api_url: str):
    try:
        response = requests.get(f"{api_url}/stats", timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception:
        return {"total_scammers": 0, "total_reports": 0, "by_type": [], "by_risk": []}

@st.cache_data(ttl=60)
def fetch_reports(api_url: str, limit: int = 100):
    try:
        response = requests.get(f"{api_url}/reports/recent", params={"limit": limit}, timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception:
        return []


def risk_color(risk: str) -> str:
    return {
        "CRITICAL": "#d71920",
        "HIGH": "#f46d43",
        "MEDIUM": "#fdae61",
        "LOW": "#abd9e9",
    }.get(risk, "#bdbdbd")


if view_type == "Overview":
    stats = fetch_stats(API_URL)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(
            f"""
<div class="metric-card">
    <div>Total Scammers Blocked</div>
    <div class="metric-value">{stats.get('total_scammers', 0)}</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"""
<div class="metric-card">
    <div>Total Reports</div>
    <div class="metric-value">{stats.get('total_reports', 0)}</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            """
<div class="metric-card">
    <div>Detection Coverage</div>
    <div class="metric-value">8</div>
    <small>pattern categories</small>
</div>
""",
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f"""
<div class="metric-card">
    <div>Last Updated</div>
    <div class="metric-value">{str(stats.get('last_updated', ''))[:16]}</div>
</div>
""",
            unsafe_allow_html=True,
        )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Scams by Type")
        by_type = pd.DataFrame(stats.get("by_type", []))
        if not by_type.empty:
            fig = px.pie(by_type, values="count", names="type", hole=0.4)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No scam type data available.")

    with col2:
        st.subheader("Risk Level Distribution")
        by_risk = pd.DataFrame(stats.get("by_risk", []))
        if not by_risk.empty:
            fig = px.bar(by_risk, x="level", y="count", color="level")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No risk data available.")

elif view_type == "Scam Reports":
    st.subheader("Recent Scam Reports")
    reports = fetch_reports(API_URL)
    reports_df = pd.DataFrame(reports)

    if reports_df.empty:
        st.info("No reports available. Submit reports through the API, Telegram bot, or mobile app.")
    else:
        search = st.text_input("Search identifier")
        if search:
            reports_df = reports_df[reports_df["identifier"].astype(str).str.contains(search, case=False, na=False)]

        display = reports_df[
            [
                "identifier",
                "identifier_type",
                "scam_type",
                "report_count",
                "risk_level",
                "confidence_score",
                "created_at",
                "description",
            ]
        ].copy()
        display.columns = [
            "Identifier",
            "Type",
            "Scam Type",
            "Reports",
            "Risk",
            "Confidence",
            "Created At",
            "Description",
        ]
        display["Confidence"] = display["Confidence"].apply(lambda value: f"{float(value) * 100:.0f}%" if pd.notna(value) else "")
        st.dataframe(display, use_container_width=True)

        csv = display.to_csv(index=False)
        st.download_button("Download CSV", csv, "scam_reports.csv", "text/csv")

elif view_type == "Analytics":
    reports = fetch_reports(API_URL)
    reports_df = pd.DataFrame(reports)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Scam Type Distribution")
        if not reports_df.empty:
            fig = px.bar(
                reports_df,
                x="scam_type",
                color="risk_level",
                title="Reports by scam type and risk",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No analytics data available.")

    with col2:
        st.subheader("Confidence Distribution")
        if not reports_df.empty and "confidence_score" in reports_df:
            fig = px.histogram(reports_df, x="confidence_score", nbins=20)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No confidence data available.")

    st.subheader("High Risk Reports")
    if not reports_df.empty:
        high_risk = reports_df[reports_df["risk_level"].isin(["CRITICAL", "HIGH"])]
        for _, row in high_risk.head(10).iterrows():
            color = risk_color(row.get("risk_level", "UNKNOWN"))
            st.markdown(
                f"""
<div class="alert-box" style="border-left-color: {color}">
    <strong>{row.get('identifier')}</strong> - {row.get('scam_type', 'Unknown')}
    <br>
    <small>Risk: {row.get('risk_level', 'UNKNOWN')} | Reports: {row.get('report_count', 0)}</small>
</div>
""",
                unsafe_allow_html=True,
            )
    else:
        st.info("No high-risk reports found.")

elif view_type == "Settings":
    st.subheader("Detection Settings")
    confidence_threshold = st.slider("Confidence Threshold", 0.0, 1.0, 0.5, 0.05)
    st.write(f"Messages with confidence above {confidence_threshold:.2f} are flagged.")

    auto_block = st.checkbox("Auto-block high-risk numbers")
    if auto_block:
        st.info("Numbers with CRITICAL risk will be automatically blocked.")

    st.subheader("Notification Settings")
    admin_email = st.text_input("Admin Email for Alerts", "admin@kesiwa.ke")
    webhook_url = st.text_input("Webhook URL for partners")

    if st.button("Save Settings"):
        st.success("Settings saved locally for this session.")
