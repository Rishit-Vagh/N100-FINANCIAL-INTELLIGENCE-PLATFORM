import streamlit as st
import plotly.express as px
import pandas as pd
import sqlite3
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

st.set_page_config(page_title="Sector Analysis | Nifty 100", layout="wide", initial_sidebar_state="expanded")
st.title("🏭 Sector Analysis")

@st.cache_data(ttl=600)
def load_sector_data():
    conn = sqlite3.connect('db/nifty100.db')
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id
    )
    SELECT f.company_id, c.company_name, s.broad_sector, s.sub_sector,
           f.return_on_equity_pct, f.net_profit_margin_pct, f.debt_to_equity,
           f.revenue_cagr_5yr, f.composite_quality_score,
           m.pe_ratio, m.market_cap_crore,
           p.sales
    FROM financial_ratios f
    JOIN LatestYear ly ON f.company_id = ly.company_id AND f.year = ly.max_year
    LEFT JOIN companies c ON f.company_id = c.id
    LEFT JOIN sectors s ON f.company_id = s.company_id
    LEFT JOIN market_cap m ON f.company_id = m.company_id AND f.year = m.year
    LEFT JOIN profitandloss p ON f.company_id = p.company_id AND f.year = p.year
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df

df = load_sector_data()
df = df.dropna(subset=['broad_sector'])

sectors = sorted(df['broad_sector'].dropna().unique().tolist())
selected_sector = st.selectbox("Select Sector:", ["All Sectors"] + sectors)

plot_df = df if selected_sector == "All Sectors" else df[df['broad_sector'] == selected_sector]
plot_df = plot_df.dropna(subset=['sales', 'return_on_equity_pct', 'market_cap_crore'])

# --- Bubble Chart ---
st.markdown("### 🔵 Bubble Chart — Revenue vs ROE (Bubble = Market Cap)")
fig_bubble = px.scatter(
    plot_df,
    x='sales', y='return_on_equity_pct',
    size='market_cap_crore', color='sub_sector',
    hover_name='company_name',
    labels={'sales': 'Revenue (₹ Cr)', 'return_on_equity_pct': 'ROE (%)',
            'market_cap_crore': 'Market Cap (₹ Cr)', 'sub_sector': 'Sub-Sector'},
    size_max=60, height=500
)
fig_bubble.update_layout(legend=dict(x=1, y=1))
st.plotly_chart(fig_bubble, use_container_width=True)

# --- Sector Median KPI Bar Chart ---
st.markdown("### 📊 Sector Median KPIs")
grp = df.groupby('broad_sector').agg(
    Avg_ROE=('return_on_equity_pct', 'median'),
    Avg_NPM=('net_profit_margin_pct', 'median'),
    Avg_DE=('debt_to_equity', 'median'),
    Avg_RevCAGR=('revenue_cagr_5yr', 'median'),
    Avg_Score=('composite_quality_score', 'median')
).reset_index()

metric_to_show = st.selectbox("Metric for Bar Chart:", ['Avg_ROE', 'Avg_NPM', 'Avg_DE', 'Avg_RevCAGR', 'Avg_Score'],
                               format_func=lambda x: x.replace('Avg_', ''))

fig_bar = px.bar(grp.sort_values(metric_to_show, ascending=True),
                  x=metric_to_show, y='broad_sector', orientation='h',
                  color=metric_to_show, color_continuous_scale='Blues',
                  labels={metric_to_show: metric_to_show.replace('Avg_', ''), 'broad_sector': 'Sector'})
fig_bar.update_layout(height=380, margin=dict(t=10))
st.plotly_chart(fig_bar, use_container_width=True)
