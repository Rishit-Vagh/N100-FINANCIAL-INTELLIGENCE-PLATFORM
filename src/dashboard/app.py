import streamlit as st

st.set_page_config(
    page_title="Nifty 100 Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.sidebar.title("📈 Nifty 100 Analytics")
st.sidebar.markdown("---")
st.sidebar.markdown("### Navigation")
st.sidebar.markdown("""
- 🏠 **Home** – Market Overview
- 🏢 **Company Profile** – Deep Dive
- 🔍 **Screener** – Filter Companies
- 👥 **Peer Comparison** – Group Rankings
- 📉 **Trend Analysis** – Multi-Metric Trends
- 🏭 **Sector Analysis** – Sector Bubble Chart
- 💰 **Capital Allocation** – Cash Flow Patterns
- 📄 **Annual Reports** – Report Links
""")

st.title("📈 Nifty 100 Financial Intelligence Platform")
st.markdown("""
Welcome to the **Nifty 100 Analytics Dashboard** — your comprehensive platform for financial analysis 
of India's top 100 listed companies.

Use the sidebar to navigate between screens, or click one of the quick links below.
""")

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.info("🏠 **Home**\nMarket KPIs & sector overview")
with col2:
    st.info("🏢 **Profile**\nDeep dive into any company")
with col3:
    st.info("🔍 **Screener**\nFilter with 10 metrics + presets")
with col4:
    st.info("👥 **Peers**\nPercentile rank vs peer group")
