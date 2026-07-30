import streamlit as st
import pandas as pd
import sqlite3
import io
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

st.set_page_config(page_title="Screener | Nifty 100", layout="wide", initial_sidebar_state="expanded")
st.title("🔍 Financial Screener")

PRESETS = {
    "Quality Compounder": dict(roe_min=15.0, de_max=1.0, fcf_min=0.0, revenue_cagr_min=10.0),
    "Value Pick":         dict(pe_max=20.0, pb_max=3.0, de_max=2.0, dividend_yield_min=1.0),
    "Growth Accelerator": dict(pat_cagr_min=20.0, revenue_cagr_min=15.0, de_max=2.0),
    "Dividend Champion":  dict(dividend_yield_min=2.0, dividend_payout_max=80.0, fcf_min=0.0),
    "Debt-Free Blue Chip":dict(de_max=0.0, roe_min=12.0),
    "Turnaround Watch":   dict(revenue_cagr_3yr_min=10.0, fcf_min=0.0),
}

@st.cache_data(ttl=600)
def load_screener_data():
    conn = sqlite3.connect('db/nifty100.db')
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id
    )
    SELECT f.company_id, c.company_name, s.broad_sector,
           f.composite_quality_score, f.return_on_equity_pct, f.debt_to_equity,
           f.free_cash_flow_cr, f.revenue_cagr_5yr, f.pat_cagr_5yr, f.revenue_cagr_3yr,
           f.net_profit_margin_pct, f.interest_coverage, f.icr_label,
           f.dividend_payout_ratio_pct,
           m.pe_ratio, m.pb_ratio, m.dividend_yield_pct, m.market_cap_crore,
           p.sales, p.net_profit
    FROM financial_ratios f
    JOIN LatestYear ly ON f.company_id = ly.company_id AND f.year = ly.max_year
    LEFT JOIN market_cap m ON f.company_id = m.company_id AND f.year = m.year
    LEFT JOIN profitandloss p ON f.company_id = p.company_id AND f.year = p.year
    LEFT JOIN sectors s ON f.company_id = s.company_id
    LEFT JOIN companies c ON f.company_id = c.id
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df

df = load_screener_data()

# --- Preset Buttons ---
st.markdown("### ⚡ Quick Presets")
preset_cols = st.columns(6)
selected_preset = None
for i, name in enumerate(PRESETS.keys()):
    if preset_cols[i].button(name, use_container_width=True):
        selected_preset = name

# --- Sliders ---
st.sidebar.markdown("## Filter Metrics")

if selected_preset:
    preset_vals = PRESETS[selected_preset]
    st.sidebar.success(f"Loaded: **{selected_preset}**")
else:
    preset_vals = {}

def get_val(key, default):
    return preset_vals.get(key, default)

roe_min        = st.sidebar.slider("ROE Min (%)", -50.0, 100.0, float(get_val('roe_min', 0.0)), 0.5)
de_max         = st.sidebar.slider("D/E Max", 0.0, 10.0, float(get_val('de_max', 10.0)), 0.1)
fcf_min        = st.sidebar.slider("FCF Min (₹ Cr)", -5000.0, 50000.0, float(get_val('fcf_min', -5000.0)), 100.0)
rev_cagr_min   = st.sidebar.slider("Revenue CAGR 5yr Min (%)", -50.0, 60.0, float(get_val('revenue_cagr_min', -50.0)), 1.0)
pat_cagr_min   = st.sidebar.slider("PAT CAGR 5yr Min (%)", -100.0, 100.0, float(get_val('pat_cagr_min', -100.0)), 1.0)
opm_min        = st.sidebar.slider("OPM Min (%)", 0.0, 60.0, 0.0, 1.0)
pe_max         = st.sidebar.slider("P/E Max", 0.0, 200.0, float(get_val('pe_max', 200.0)), 1.0)
pb_max         = st.sidebar.slider("P/B Max", 0.0, 30.0, float(get_val('pb_max', 30.0)), 0.1)
div_yield_min  = st.sidebar.slider("Dividend Yield Min (%)", 0.0, 10.0, float(get_val('dividend_yield_min', 0.0)), 0.1)
icr_min        = st.sidebar.slider("ICR Min", 0.0, 50.0, 0.0, 0.5)

# --- Apply Filters ---
filtered = df.copy()

# Replace 'Debt Free' ICR with large number for filtering
filtered['_icr_eff'] = filtered.apply(
    lambda r: 9999.0 if str(r.get('icr_label', '')).strip() == 'Debt Free' else r.get('interest_coverage', None),
    axis=1
)

filtered = filtered[filtered['return_on_equity_pct'].fillna(-999) >= roe_min]
# D/E max — skip Financials sector
filtered = filtered[
    (filtered['debt_to_equity'].fillna(999) <= de_max) |
    (filtered['broad_sector'] == 'Financials')
]
filtered = filtered[filtered['free_cash_flow_cr'].fillna(-999999) >= fcf_min]
filtered = filtered[filtered['revenue_cagr_5yr'].fillna(-999) >= rev_cagr_min]
filtered = filtered[filtered['pat_cagr_5yr'].fillna(-999) >= pat_cagr_min]
filtered = filtered[filtered['pe_ratio'].fillna(9999) <= pe_max]
filtered = filtered[filtered['pb_ratio'].fillna(9999) <= pb_max]
filtered = filtered[filtered['dividend_yield_pct'].fillna(0) >= div_yield_min]
filtered = filtered[filtered['_icr_eff'].fillna(0) >= icr_min]

filtered = filtered.sort_values('composite_quality_score', ascending=False)

# --- Result Table ---
st.markdown(f"### 📋 Results — **{len(filtered)} companies** match your filters")

display_cols = ['company_id', 'company_name', 'broad_sector', 'composite_quality_score',
                'return_on_equity_pct', 'debt_to_equity', 'free_cash_flow_cr',
                'revenue_cagr_5yr', 'pat_cagr_5yr', 'pe_ratio', 'pb_ratio',
                'dividend_yield_pct', 'net_profit_margin_pct', 'interest_coverage', 'market_cap_crore']

display_df = filtered[display_cols].copy()
display_df.columns = ['Ticker', 'Company', 'Sector', 'Score', 'ROE%', 'D/E', 'FCF (Cr)',
                       'Rev CAGR 5yr%', 'PAT CAGR 5yr%', 'P/E', 'P/B', 'Div Yield%', 'NPM%', 'ICR', 'MCap (Cr)']

for col in display_df.select_dtypes(include='float').columns:
    display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}" if pd.notna(x) else "N/A")

st.dataframe(display_df, use_container_width=True, hide_index=True)

# --- CSV Download ---
csv_buf = io.StringIO()
filtered[display_cols].to_csv(csv_buf, index=False)
st.download_button(
    label="⬇️ Download CSV",
    data=csv_buf.getvalue(),
    file_name="screener_results.csv",
    mime="text/csv"
)
