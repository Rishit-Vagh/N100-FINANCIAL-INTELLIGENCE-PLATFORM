import sqlite3
import pandas as pd
import streamlit as st

DB_PATH = 'db/nifty100.db'

@st.cache_data(ttl=600)
def _run_query(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    return df

@st.cache_data(ttl=600)
def get_companies():
    query = "SELECT * FROM companies"
    return _run_query(query)

@st.cache_data(ttl=600)
def get_ratios(ticker=None, year=None):
    query = "SELECT * FROM financial_ratios"
    conditions = []
    params = []
    
    if ticker:
        conditions.append("company_id = ?")
        params.append(ticker)
    if year:
        conditions.append("year = ?")
        params.append(year)
        
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
        
    return _run_query(query, params)

@st.cache_data(ttl=600)
def get_pl(ticker=None):
    query = "SELECT * FROM profitandloss"
    if ticker:
        query += " WHERE company_id = ?"
        return _run_query(query, (ticker,))
    return _run_query(query)

@st.cache_data(ttl=600)
def get_bs(ticker=None):
    query = "SELECT * FROM balancesheet"
    if ticker:
        query += " WHERE company_id = ?"
        return _run_query(query, (ticker,))
    return _run_query(query)

@st.cache_data(ttl=600)
def get_cf(ticker=None):
    query = "SELECT * FROM cashflow"
    if ticker:
        query += " WHERE company_id = ?"
        return _run_query(query, (ticker,))
    return _run_query(query)

@st.cache_data(ttl=600)
def get_sectors():
    query = "SELECT * FROM sectors"
    return _run_query(query)

@st.cache_data(ttl=600)
def get_peers(group_name=None):
    query = "SELECT * FROM peer_groups"
    if group_name:
        query += " WHERE peer_group_name = ?"
        return _run_query(query, (group_name,))
    return _run_query(query)

@st.cache_data(ttl=600)
def get_valuation(ticker=None):
    query = "SELECT * FROM market_cap"
    if ticker:
        query += " WHERE company_id = ?"
        return _run_query(query, (ticker,))
    return _run_query(query)

@st.cache_data(ttl=600)
def get_documents():
    try:
        return pd.read_excel('supporting datasets-/supporting datasets/documents.xlsx')
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=600)
def get_prosandcons():
    try:
        return pd.read_excel('supporting datasets-/supporting datasets/prosandcons.xlsx')
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=600)
def get_latest_ratios_with_market_cap():
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year
        FROM financial_ratios
        GROUP BY company_id
    )
    SELECT f.*, m.pe_ratio, m.pb_ratio, m.dividend_yield_pct, m.market_cap_crore, m.ev_ebitda,
           p.sales, p.net_profit, s.broad_sector, s.sub_sector, c.company_name
    FROM financial_ratios f
    JOIN LatestYear ly ON f.company_id = ly.company_id AND f.year = ly.max_year
    LEFT JOIN market_cap m ON f.company_id = m.company_id AND f.year = m.year
    LEFT JOIN profitandloss p ON f.company_id = p.company_id AND f.year = p.year
    LEFT JOIN sectors s ON f.company_id = s.company_id
    LEFT JOIN companies c ON f.company_id = c.id
    """
    return _run_query(query)

@st.cache_data(ttl=600)
def get_peer_percentiles(group_name=None):
    query = "SELECT * FROM peer_percentiles"
    if group_name:
        query += " WHERE peer_group_name = ?"
        return _run_query(query, (group_name,))
    return _run_query(query)
