import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import sqlite3
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

st.set_page_config(page_title="Peer Comparison | Nifty 100", layout="wide", initial_sidebar_state="expanded")
st.title("👥 Peer Comparison")

@st.cache_data(ttl=600)
def get_peer_groups():
    conn = sqlite3.connect('db/nifty100.db')
    df = pd.read_sql("SELECT DISTINCT peer_group_name FROM peer_groups ORDER BY peer_group_name", conn)
    conn.close()
    return df['peer_group_name'].tolist()

@st.cache_data(ttl=600)
def get_group_data(group_name):
    conn = sqlite3.connect('db/nifty100.db')
    pg = pd.read_sql(f"SELECT * FROM peer_groups WHERE peer_group_name = '{group_name}'", conn)
    tickers = pg['company_id'].tolist()
    if not tickers:
        conn.close()
        return pd.DataFrame(), pd.DataFrame()

    ticker_str = "','".join(tickers)
    query = f"""
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id
    )
    SELECT f.company_id, c.company_name, pg.is_benchmark,
           f.return_on_equity_pct, f.return_on_capital_employed_pct, f.net_profit_margin_pct,
           f.debt_to_equity, f.free_cash_flow_cr, f.pat_cagr_5yr, f.revenue_cagr_5yr,
           f.eps_cagr_5yr, f.interest_coverage, f.asset_turnover, f.composite_quality_score
    FROM financial_ratios f
    JOIN LatestYear ly ON f.company_id = ly.company_id AND f.year = ly.max_year
    LEFT JOIN companies c ON f.company_id = c.id
    LEFT JOIN peer_groups pg ON f.company_id = pg.company_id AND pg.peer_group_name = '{group_name}'
    WHERE f.company_id IN ('{ticker_str}')
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df, pg

groups = get_peer_groups()
selected_group = st.selectbox("Select Peer Group:", groups)
group_df, pg_meta = get_group_data(selected_group)

if group_df.empty:
    st.warning("No data available for this peer group.")
    st.stop()

companies_in_group = group_df['company_name'].tolist()
selected_company_name = st.selectbox("Select Company to Highlight:", companies_in_group)
selected_row = group_df[group_df['company_name'] == selected_company_name].iloc[0]

st.markdown("---")

# --- Radar Chart ---
RADAR_METRICS = ['return_on_equity_pct', 'return_on_capital_employed_pct', 'net_profit_margin_pct',
                 'debt_to_equity', 'free_cash_flow_cr', 'pat_cagr_5yr', 'revenue_cagr_5yr', 'composite_quality_score']
RADAR_LABELS  = ['ROE', 'ROCE', 'NPM', 'D/E', 'FCF', 'PAT CAGR', 'Rev CAGR', 'Score']

# Normalize each metric 0-1 across group
def normalize_col(series):
    mn, mx = series.min(), series.max()
    if mn == mx:
        return series.apply(lambda x: 0.5)
    return (series - mn) / (mx - mn)

for m in RADAR_METRICS:
    group_df[f'{m}_norm'] = normalize_col(group_df[m].fillna(0))

# Invert D/E (lower is better)
group_df['debt_to_equity_norm'] = 1 - group_df['debt_to_equity_norm']

peer_avg = [group_df[f'{m}_norm'].mean() for m in RADAR_METRICS]
company_vals = [group_df[group_df['company_name'] == selected_company_name][f'{m}_norm'].values[0] for m in RADAR_METRICS]

# Close the loop
peer_avg_loop = peer_avg + peer_avg[:1]
company_vals_loop = company_vals + company_vals[:1]
labels_loop = RADAR_LABELS + RADAR_LABELS[:1]

col1, col2 = st.columns([1, 1])

with col1:
    st.markdown(f"### 📡 Radar — {selected_company_name} vs Peer Average")
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=peer_avg_loop, theta=labels_loop,
                                   fill=None, name='Peer Avg',
                                   line=dict(color='grey', dash='dash', width=2)))
    fig.add_trace(go.Scatterpolar(r=company_vals_loop, theta=labels_loop,
                                   fill='toself', name=selected_company_name,
                                   line=dict(color='#2196F3', width=2),
                                   fillcolor='rgba(33,150,243,0.2)'))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
                      showlegend=True, height=420)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("### 📊 Group KPI Comparison")
    disp_cols = ['company_name', 'composite_quality_score', 'return_on_equity_pct',
                 'return_on_capital_employed_pct', 'net_profit_margin_pct',
                 'debt_to_equity', 'revenue_cagr_5yr']
    table_df = group_df[disp_cols].copy()
    table_df.columns = ['Company', 'Score', 'ROE%', 'ROCE%', 'NPM%', 'D/E', 'Rev CAGR%']
    
    # highlight benchmark
    def highlight_benchmark(row):
        original_row = group_df[group_df['company_name'] == row['Company']]
        if not original_row.empty and original_row.iloc[0].get('is_benchmark') == 1:
            return ['background-color: #FFD700'] * len(row)
        return [''] * len(row)

    for col in ['Score', 'ROE%', 'ROCE%', 'NPM%', 'D/E', 'Rev CAGR%']:
        table_df[col] = table_df[col].apply(lambda x: f"{x:.2f}" if pd.notna(x) else "N/A")
    
    st.dataframe(table_df.style.apply(highlight_benchmark, axis=1),
                 use_container_width=True, hide_index=True)
