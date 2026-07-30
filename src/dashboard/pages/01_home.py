import streamlit as st
import plotly.express as px
import pandas as pd
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))
from src.dashboard.utils.db import get_latest_ratios_with_market_cap, get_sectors

st.set_page_config(page_title="Home | Nifty 100", layout="wide", initial_sidebar_state="expanded")
st.title("🏠 Market Overview")

year = st.sidebar.selectbox("Select Year", list(range(2024, 2018, -1)), index=0)

@st.cache_data(ttl=600)
def load_data(year):
    import sqlite3
    import pandas as pd
    conn = sqlite3.connect('db/nifty100.db')
    query = f"""
    SELECT f.*, m.pe_ratio, m.pb_ratio, m.dividend_yield_pct, m.market_cap_crore,
           p.sales, p.net_profit, s.broad_sector, s.sub_sector, c.company_name
    FROM financial_ratios f
    LEFT JOIN market_cap m ON f.company_id = m.company_id AND f.year = m.year
    LEFT JOIN profitandloss p ON f.company_id = p.company_id AND f.year = p.year
    LEFT JOIN sectors s ON f.company_id = s.company_id
    LEFT JOIN companies c ON f.company_id = c.id
    WHERE f.year = {year}
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df

df = load_data(year)

if df.empty:
    st.warning(f"No data available for year {year}. Try selecting another year.")
    st.stop()

# --- 6 Summary KPI Tiles ---
st.markdown("### 📊 Key Market Metrics")
avg_roe = df['return_on_equity_pct'].mean()
med_pe = df['pe_ratio'].median()
med_de = df['debt_to_equity'].median()
total_cos = df['company_id'].nunique()
med_rev_cagr = df['revenue_cagr_5yr'].median()
debt_free = (df['debt_to_equity'] == 0).sum()

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Avg ROE (%)", f"{avg_roe:.1f}" if pd.notna(avg_roe) else "N/A")
c2.metric("Median P/E", f"{med_pe:.1f}" if pd.notna(med_pe) else "N/A")
c3.metric("Median D/E", f"{med_de:.2f}" if pd.notna(med_de) else "N/A")
c4.metric("Total Companies", total_cos)
c5.metric("Median Rev CAGR 5yr (%)", f"{med_rev_cagr:.1f}" if pd.notna(med_rev_cagr) else "N/A")
c6.metric("Debt-Free Companies", int(debt_free))

st.markdown("---")

# --- Sector Breakdown Donut Chart ---
col1, col2 = st.columns([1, 1])

with col1:
    st.markdown("### 🍩 Sector Breakdown")
    sector_counts = df.groupby('broad_sector')['company_id'].nunique().reset_index()
    sector_counts.columns = ['Sector', 'Companies']
    fig_donut = px.pie(sector_counts, values='Companies', names='Sector',
                       hole=0.45, title=f"Companies per Sector ({year})",
                       color_discrete_sequence=px.colors.qualitative.Set3)
    fig_donut.update_traces(textposition='inside', textinfo='percent+label')
    fig_donut.update_layout(showlegend=False, height=420)
    st.plotly_chart(fig_donut, use_container_width=True)

with col2:
    st.markdown("### 🏆 Top 5 by Composite Quality Score")
    top5 = df[['company_id', 'company_name', 'broad_sector', 'composite_quality_score',
                'return_on_equity_pct', 'debt_to_equity', 'revenue_cagr_5yr']].dropna(
        subset=['composite_quality_score']).nlargest(5, 'composite_quality_score')
    top5.columns = ['Ticker', 'Company', 'Sector', 'Score', 'ROE %', 'D/E', 'Rev CAGR 5yr %']
    top5 = top5.reset_index(drop=True)
    for col in ['Score', 'ROE %', 'D/E', 'Rev CAGR 5yr %']:
        top5[col] = top5[col].apply(lambda x: f"{x:.2f}" if pd.notna(x) else "N/A")
    st.dataframe(top5, use_container_width=True, hide_index=True)

    st.markdown("### 📈 ROE Distribution")
    fig_hist = px.histogram(df.dropna(subset=['return_on_equity_pct']),
                            x='return_on_equity_pct', nbins=20,
                            labels={'return_on_equity_pct': 'ROE (%)'},
                            color_discrete_sequence=['#2196F3'])
    fig_hist.update_layout(height=200, margin=dict(t=10, b=10))
    st.plotly_chart(fig_hist, use_container_width=True)
