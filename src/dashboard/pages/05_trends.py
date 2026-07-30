import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import sqlite3
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

st.set_page_config(page_title="Trend Analysis | Nifty 100", layout="wide", initial_sidebar_state="expanded")
st.title("📉 Trend Analysis")

@st.cache_data(ttl=600)
def get_all_companies():
    conn = sqlite3.connect('db/nifty100.db')
    df = pd.read_sql("SELECT id, company_name FROM companies ORDER BY company_name", conn)
    conn.close()
    return df

@st.cache_data(ttl=600)
def get_ratio_history(ticker):
    conn = sqlite3.connect('db/nifty100.db')
    df = pd.read_sql(f"SELECT * FROM financial_ratios WHERE company_id = '{ticker}' ORDER BY year", conn)
    conn.close()
    return df

METRIC_OPTIONS = {
    "ROE (%)": "return_on_equity_pct",
    "ROCE (%)": "return_on_capital_employed_pct",
    "Net Profit Margin (%)": "net_profit_margin_pct",
    "D/E Ratio": "debt_to_equity",
    "Revenue CAGR 5yr (%)": "revenue_cagr_5yr",
    "PAT CAGR 5yr (%)": "pat_cagr_5yr",
    "FCF (₹ Cr)": "free_cash_flow_cr",
    "Interest Coverage": "interest_coverage",
    "Asset Turnover": "asset_turnover",
    "Composite Score": "composite_quality_score",
}

companies_df = get_all_companies()
selected_name = st.selectbox("Search Company:", companies_df['company_name'].tolist())
ticker = companies_df[companies_df['company_name'] == selected_name]['id'].values[0]

selected_metrics = st.multiselect("Select up to 3 Metrics to Overlay:",
                                   list(METRIC_OPTIONS.keys()),
                                   default=["ROE (%)", "ROCE (%)"])

if len(selected_metrics) > 3:
    st.warning("Please select at most 3 metrics.")
    selected_metrics = selected_metrics[:3]

df = get_ratio_history(ticker)

if df.empty:
    st.warning("No historical data available for this company.")
    st.stop()

df = df.sort_values('year').tail(10)

if not selected_metrics:
    st.info("Please select at least 1 metric to view.")
    st.stop()

fig = go.Figure()
colors = ['#2196F3', '#E91E63', '#FF9800']
for i, metric_label in enumerate(selected_metrics):
    col = METRIC_OPTIONS[metric_label]
    if col not in df.columns:
        continue
    series = df[['year', col]].dropna()
    if series.empty:
        continue
    # YoY % change
    series['yoy'] = series[col].pct_change() * 100
    fig.add_trace(go.Scatter(x=series['year'], y=series[col],
                              mode='lines+markers+text',
                              name=metric_label,
                              line=dict(color=colors[i], width=2),
                              text=[f"{v:.1f}%" if pd.notna(v) else "" for v in series['yoy']],
                              textposition='top center'))

fig.update_layout(height=450, title=f"{selected_name} — Multi-Metric Trend",
                  xaxis_title="Year", yaxis_title="Value",
                  legend=dict(x=0, y=1), hovermode='x unified')
st.plotly_chart(fig, use_container_width=True)
st.caption("Annotations show Year-over-Year % change on each data point.")
