import streamlit as st
import pandas as pd
import sqlite3
import requests
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

st.set_page_config(page_title="Annual Reports | Nifty 100", layout="wide", initial_sidebar_state="expanded")
st.title("📄 Annual Reports")

@st.cache_data(ttl=600)
def get_all_companies():
    conn = sqlite3.connect('db/nifty100.db')
    df = pd.read_sql("SELECT id, company_name FROM companies ORDER BY company_name", conn)
    conn.close()
    return df

@st.cache_data(ttl=600)
def get_documents():
    try:
        df = pd.read_excel('supporting datasets-/supporting datasets/documents.xlsx')
        return df
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=3600)
def check_url_status(url):
    try:
        r = requests.head(url, timeout=5)
        return r.status_code == 200
    except Exception:
        return False

companies_df = get_all_companies()
docs_df = get_documents()

selected_name = st.selectbox("Search Company:", companies_df['company_name'].tolist())
ticker = companies_df[companies_df['company_name'] == selected_name]['id'].values[0]

st.markdown(f"### 📋 Annual Reports for **{selected_name}** (`{ticker}`)")

if docs_df.empty:
    st.warning("Documents data not found.")
    st.stop()

# Filter to this company — try common column patterns
company_docs = pd.DataFrame()
for col in docs_df.columns:
    if 'company' in col.lower() or 'ticker' in col.lower() or 'id' in col.lower():
        matches = docs_df[docs_df[col].astype(str).str.upper() == ticker.upper()]
        if not matches.empty:
            company_docs = matches
            break

if company_docs.empty:
    st.info(f"No annual report links found for **{selected_name}**.")
    st.stop()

# Find year and URL columns
year_col = next((c for c in company_docs.columns if 'year' in c.lower()), None)
url_col  = next((c for c in company_docs.columns if 'url' in c.lower() or 'link' in c.lower() or 'pdf' in c.lower()), None)

if not url_col:
    st.warning("Could not detect URL column in documents.xlsx.")
    st.dataframe(company_docs, use_container_width=True)
    st.stop()

for _, row in company_docs.iterrows():
    year = row[year_col] if year_col else "N/A"
    url  = row[url_col]
    col1, col2 = st.columns([1, 5])
    with col1:
        st.markdown(f"**{year}**")
    with col2:
        if pd.notna(url) and str(url).startswith('http'):
            is_ok = check_url_status(str(url))
            if is_ok:
                st.markdown(f"[📥 Download Annual Report]({url})")
            else:
                st.markdown("🔴 **Report unavailable**")
        else:
            st.markdown("🔴 **Report unavailable**")
