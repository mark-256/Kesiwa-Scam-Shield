import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import requests
import json
import numpy as np

# Page config
st.set_page_config(
    page_title="Kesiwa - Kenya Scam Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Kenyan feel
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    .main-header {
        text-align: center;
        color: white;
        padding: 2rem;
        border-radius: 10px;
        background: rgba(0,0,0,0.3);
        margin-bottom: 2rem;
    }
    .stat-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        text-align: center;
    }
    .stat-number {
        font-size: 2.5rem;
        font-weight: bold;
        color: #667eea;
    }
    .warning-text {
        color: #ff6b6b;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# API connection
API_BASE_URL = "http://localhost:8000/api/v1"

@st.cache_data(ttl=300)  # Cache for 5 minutes
def fetch_stats():
    """Fetch statistics from API"""
    try:
        response = requests.get(f"{API_BASE_URL}/stats", timeout=5)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return {"total_scammers": 0, "total_reports": 0, "top_scam_types": []}

@st.cache_data(ttl=300)
def fetch_recent_reports(limit=50):
    """Fetch recent scam reports"""
    try:
        response = requests.get(f"{API_BASE_URL}/reports/recent?limit={limit}", timeout=5)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return []

@st.cache_data(ttl=3600)
def fetch_hotspots():
    """Fetch scam hotspots in Kenya"""
    # This would come from geolocation data in production
    return [
        {"area": "Nairobi CBD", "reports": 145, "risk": "High"},
        {"area": "Mombasa", "reports": 89, "risk": "Medium"},
        {"area": "Kisumu", "reports": 67, "risk": "Medium"},
        {"area": "Nakuru", "reports": 54, "risk": "Low"},
        {"area": "Eldoret", "reports": 42, "risk": "Low"},
    ]

# Header
st.markdown("""
<div class="main-header">
    <h1>🛡️ Kesiwa Anti-Scam Dashboard</h1>
    <p>Real-time scam intelligence for Kenya | Protecting our digital economy</p>
</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.image("https://via.placeholder.com/300x100?text=Kesiwa+Logo", use_column_width=True)
    st.markdown("## 📊 Filters")
    
    time_range = st.selectbox(
        "Time Range",
        ["Today", "Last 7 Days", "Last 30 Days", "All Time"]
    )
    
    scam_type_filter = st.multiselect(
        "Scam Type",
        ["Investment", "SIM Swap", "Phishing", "Romance", "Prize", "Other"],
        default=[]
    )
    
    st.markdown("---")
    st.markdown("### 📞 Need Help?")
    st.info("""
    **Report a scam:**  
    Telegram: @KesiwaBot  
    SMS: 1555 (Free)  
    
    **Emergency:**  
    Report to Police: 999  
    KE-CIRT: 0703 042 000
    """)

# Main content
col1, col2, col3, col4 = st.columns(4)

stats = fetch_stats()

with col1:
    st.markdown("""
    <div class="stat-card">
        <div class="stat-number">{}</div>
        <div>Scammers Blocked</div>
        <small>+12 this week</small>
    </div>
    """.format(stats.get('total_scammers', 0)), unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="stat-card">
        <div class="stat-number">{}</div>
        <div>User Reports</div>
        <small>+45 today</small>
    </div>
    """.format(stats.get('total_reports', 0)), unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="stat-card">
        <div class="stat-number">KSH {}M</div>
        <div>Estimated Savings</div>
        <small>Based on user reports</small>
    </div>
    """.format(stats.get('estimated_savings', 12.5)), unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="stat-card">
        <div class="stat-number">{}ms</div>
        <div>Avg Response Time</div>
        <small>API latency</small>
    </div>
    """.format(stats.get('avg_response_time', 87)), unsafe_allow_html=True)

# Two-column layout for charts
col1, col2 = st.columns(2)

with col1:
    st.markdown("### 📈 Scam Trends (Last 30 Days)")
    
    # Sample trend data (replace with real data)
    trend_data = pd.DataFrame({
        'date': pd.date_range(start='2024-01-01', periods=30, freq='D'),
        'reports': np.random.randint(10, 50, 30)
    })
    
    fig = px.line(trend_data, x='date', y='reports', 
                  title="Daily scam reports",
                  labels={'reports': 'Number of Reports', 'date': 'Date'})
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("### 🎯 Scam Types Distribution")
    
    scam_types = stats.get('top_scam_types', [
        {"scam_type": "Investment", "count": 234},
        {"scam_type": "SIM Swap", "count": 189},
        {"scam_type": "Phishing", "count": 156},
        {"scam_type": "Romance", "count": 98},
    ])
    
    df_scams = pd.DataFrame(scam_types)
    if not df_scams.empty:
        fig = px.pie(df_scams, values='count', names='scam_type', 
                     title="Most common scams in Kenya",
                     color_discrete_sequence=px.colors.qualitative.Set3)
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

# Heatmap of scam hotspots
st.markdown("### 🗺️ Scam Hotspots in Kenya")
hotspots = fetch_hotspots()
df_hotspots = pd.DataFrame(hotspots)

fig = px.bar(df_hotspots, x='area', y='reports', color='risk',
             title="Scam reports by region",
             labels={'reports': 'Number of Reports', 'area': 'Area'},
             color_discrete_map={'High': 'red', 'Medium': 'orange', 'Low': 'green'})
fig.update_layout(height=400)
st.plotly_chart(fig, use_container_width=True)

# Recent scam alerts
st.markdown("### 🚨 Recent Scam Alerts")

recent_reports = fetch_recent_reports()

if recent_reports:
    for report in recent_reports[:10]:
        with st.expander(f"⚠️ {report.get('scam_type', 'Unknown')} scam - {report.get('created_at', 'Recently')}"):
            st.markdown(f"""
            **Identifier:** `{report.get('identifier', 'N/A')}`  
            **Type:** {report.get('identifier_type', 'N/A')}  
            **Reports:** {report.get('report_count', 0)}  
            **Status:** <span class="warning-text">ACTIVE</span>
            
            **Description:** {report.get('description', 'No description provided')}
            """, unsafe_allow_html=True)
else:
    st.info("No recent reports. This is good news! 🎉")

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: white;">
    <p>📊 Data updates every 5 minutes | 🛡️ Powered by community reports | 🇰🇪 Making Kenya safer</p>
    <p><small>Report a scam: Telegram @KesiwaBot | SMS 1555 | WhatsApp 0700 000 000</small></p>
</div>
""", unsafe_allow_html=True)

# Run with: streamlit run dashboard/app.py --server.port 8501
