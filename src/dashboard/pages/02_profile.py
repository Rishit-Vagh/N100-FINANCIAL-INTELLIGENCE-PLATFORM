import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import sqlite3
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

st.set_page_config(page_title="Company Profile | Nifty 100", layout="wide", initial_sidebar_state="expanded")
st.title("🏢 Company Profile")

@st.cache_data(ttl=600)
def get_all_companies():
    conn = sqlite3.connect('db/nifty100.db')
    df = pd.read_sql("SELECT id, company_name FROM companies ORDER BY company_name", conn)
    conn.close()
    return df

@st.cache_data(ttl=600)
def get_company_data(ticker):
    conn = sqlite3.connect('db/nifty100.db')
    ratios = pd.read_sql(f"SELECT * FROM financial_ratios WHERE company_id = '{ticker}' ORDER BY year", conn)
    pl = pd.read_sql(f"SELECT * FROM profitandloss WHERE company_id = '{ticker}' ORDER BY year", conn)
    sectors = pd.read_sql(f"SELECT * FROM sectors WHERE company_id = '{ticker}'", conn)
    companies = pd.read_sql(f"SELECT * FROM companies WHERE id = '{ticker}'", conn)
    market = pd.read_sql(f"SELECT * FROM market_cap WHERE company_id = '{ticker}' ORDER BY year", conn)
    conn.close()
    return ratios, pl, sectors, companies, market

@st.cache_data(ttl=600)
def get_pros_cons(ticker):
    try:
        df = pd.read_excel('supporting datasets-/supporting datasets/prosandcons.xlsx')
        return df[df['company_id'] == ticker]
    except Exception:
        return pd.DataFrame()

companies_df = get_all_companies()
company_options = companies_df['company_name'].tolist()
tickers = companies_df['id'].tolist()

selected_name = st.selectbox("Search company name or ticker:", [""] + company_options)

if not selected_name:
    st.info("👆 Please select a company to view its profile.")
    st.stop()

# Find ticker from name
matched = companies_df[companies_df['company_name'] == selected_name]
if matched.empty:
    st.error("⚠️ Ticker not found — please try another.")
    st.stop()

ticker = matched.iloc[0]['id']
ratios, pl, sectors, company_info, market = get_company_data(ticker)

if ratios.empty:
    st.warning(f"No financial data available for {ticker}.")
    st.stop()

# Latest year ratios
latest = ratios.sort_values('year').iloc[-1]

# --- Company Card ---
sector_row = sectors.iloc[0] if not sectors.empty else None
company_row = company_info.iloc[0] if not company_info.empty else None

st.markdown(f"## {company_row['company_name'] if company_row is not None else ticker}")
col1, col2 = st.columns([2, 1])
with col1:
    if sector_row is not None:
        st.markdown(f"**Sector:** {sector_row.get('broad_sector', 'N/A')} | **Sub-Sector:** {sector_row.get('sub_sector', 'N/A')}")
    st.markdown(f"**NSE Ticker:** `{ticker}`")
    if company_row is not None and 'about' in company_row.index and pd.notna(company_row.get('about')):
        st.markdown(f"_{company_row['about']}_")

st.markdown("---")

# --- 6 KPI Tiles ---
st.markdown("### 📊 Latest Year KPIs")
k1, k2, k3, k4, k5, k6 = st.columns(6)

def fmt(val, decimals=1):
    return f"{val:.{decimals}f}" if pd.notna(val) else "N/A"

k1.metric("ROE (%)", fmt(latest.get('return_on_equity_pct')))
k2.metric("ROCE (%)", fmt(latest.get('return_on_capital_employed_pct')))
k3.metric("Net Profit Margin (%)", fmt(latest.get('net_profit_margin_pct')))
k4.metric("D/E Ratio", fmt(latest.get('debt_to_equity'), 2))
k5.metric("Rev CAGR 5yr (%)", fmt(latest.get('revenue_cagr_5yr')))
k6.metric("FCF (₹ Cr)", fmt(latest.get('free_cash_flow_cr'), 0))

st.markdown("---")

# --- Charts ---
col_a, col_b = st.columns(2)

with col_a:
    st.markdown("### 📊 Revenue & Net Profit (10 Years)")
    if not pl.empty:
        pl_chart = pl[['year', 'sales', 'net_profit']].dropna().sort_values('year').tail(10)
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(x=pl_chart['year'], y=pl_chart['sales'], name='Revenue (₹ Cr)', marker_color='#2196F3'))
        fig_bar.add_trace(go.Bar(x=pl_chart['year'], y=pl_chart['net_profit'], name='Net Profit (₹ Cr)', marker_color='#4CAF50'))
        fig_bar.update_layout(barmode='group', height=350, margin=dict(t=10))
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("No P&L data available.")

with col_b:
    st.markdown("### 📈 ROE & ROCE Trend (10 Years)")
    if not ratios.empty:
        r_chart = ratios[['year', 'return_on_equity_pct', 'return_on_capital_employed_pct']].dropna().sort_values('year').tail(10)
        fig_line = go.Figure()
        fig_line.add_trace(go.Scatter(x=r_chart['year'], y=r_chart['return_on_equity_pct'],
                                       name='ROE (%)', mode='lines+markers', line=dict(color='#E91E63')))
        fig_line.add_trace(go.Scatter(x=r_chart['year'], y=r_chart['return_on_capital_employed_pct'],
                                       name='ROCE (%)', mode='lines+markers', line=dict(color='#FF9800'),
                                       yaxis='y2'))
        fig_line.update_layout(
            height=350, margin=dict(t=10),
            yaxis=dict(title='ROE (%)'),
            yaxis2=dict(title='ROCE (%)', overlaying='y', side='right'),
            legend=dict(x=0, y=1)
        )
        st.plotly_chart(fig_line, use_container_width=True)
    else:
        st.info("No ratio data available.")

# --- Pros & Cons ---
st.markdown("---")
st.markdown("### ✅ Pros & ❌ Cons")
pc_df = get_pros_cons(ticker)
if not pc_df.empty:
    pc1, pc2 = st.columns(2)
    with pc1:
        st.markdown("**✅ Pros**")
        pros = pc_df[pc_df.get('type', '') == 'pro'] if 'type' in pc_df.columns else pc_df.iloc[:len(pc_df)//2]
        for _, row in pros.iterrows():
            st.markdown(f"🟢 {row.get('description', row.iloc[1])}")
    with pc2:
        st.markdown("**❌ Cons**")
        cons = pc_df[pc_df.get('type', '') == 'con'] if 'type' in pc_df.columns else pc_df.iloc[len(pc_df)//2:]
        for _, row in cons.iterrows():
            st.markdown(f"🔴 {row.get('description', row.iloc[1])}")
else:
    st.info("No pros/cons data available for this company.")
