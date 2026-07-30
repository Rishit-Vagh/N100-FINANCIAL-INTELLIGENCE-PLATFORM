import sqlite3
import pandas as pd
import numpy as np
import os

def run_valuation():
    conn = sqlite3.connect('db/nifty100.db')

    # Get latest year per company
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id
    )
    SELECT f.company_id, c.company_name, s.broad_sector,
           m.pe_ratio, m.pb_ratio, m.ev_ebitda, m.market_cap_crore,
           f.free_cash_flow_cr, f.year
    FROM financial_ratios f
    JOIN LatestYear ly ON f.company_id = ly.company_id AND f.year = ly.max_year
    LEFT JOIN companies c ON f.company_id = c.id
    LEFT JOIN sectors s ON f.company_id = s.company_id
    LEFT JOIN market_cap m ON f.company_id = m.company_id AND f.year = m.year
    """
    df = pd.read_sql(query, conn)

    # Compute FCF Yield
    df['fcf_yield_pct'] = df.apply(
        lambda r: (r['free_cash_flow_cr'] / r['market_cap_crore'] * 100)
        if pd.notna(r['free_cash_flow_cr']) and pd.notna(r['market_cap_crore']) and r['market_cap_crore'] > 0
        else None,
        axis=1
    )

    # Sector median P/E
    sector_median_pe = df.groupby('broad_sector')['pe_ratio'].median().rename('sector_median_pe')
    df = df.merge(sector_median_pe, on='broad_sector', how='left')

    # 5yr median P/E from all years
    all_pe_query = """
    SELECT m.company_id, m.year, m.pe_ratio
    FROM market_cap m
    WHERE m.year >= 2019
    """
    all_pe = pd.read_sql(all_pe_query, conn)
    five_yr_median = all_pe.groupby('company_id')['pe_ratio'].median().rename('pe_5yr_median')
    df = df.merge(five_yr_median, on='company_id', how='left')

    # PE vs sector median %
    df['pe_vs_sector_median_pct'] = df.apply(
        lambda r: ((r['pe_ratio'] - r['sector_median_pe']) / r['sector_median_pe'] * 100)
        if pd.notna(r['pe_ratio']) and pd.notna(r['sector_median_pe']) and r['sector_median_pe'] > 0
        else None,
        axis=1
    )

    # Flags
    def apply_flag(row):
        pe = row.get('pe_ratio')
        med = row.get('sector_median_pe')
        if pd.isna(pe) or pd.isna(med) or med <= 0:
            return 'N/A'
        if pe > med * 1.5:
            return 'Caution'
        elif pe < med * 0.7:
            return 'Discount'
        return 'Fair'

    df['flag'] = df.apply(apply_flag, axis=1)

    # Select output columns
    out_cols = ['company_id', 'company_name', 'broad_sector', 'pe_ratio', 'pb_ratio',
                'ev_ebitda', 'fcf_yield_pct', 'pe_5yr_median', 'pe_vs_sector_median_pct', 'flag']
    summary = df[out_cols].copy()
    summary.columns = ['company_id', 'company_name', 'sector', 'P/E', 'P/B',
                        'EV/EBITDA', 'FCF_yield_pct', '5yr_median_PE', 'PE_vs_sector_median_pct', 'flag']

    os.makedirs('output', exist_ok=True)
    summary.to_excel('output/valuation_summary.xlsx', index=False)
    print(f"valuation_summary.xlsx written: {len(summary)} rows")

    # Only Caution / Discount
    flags = summary[summary['flag'].isin(['Caution', 'Discount'])].copy()
    flags.to_csv('output/valuation_flags.csv', index=False)
    print(f"valuation_flags.csv written: {len(flags)} rows flagged")

    conn.close()
    return summary, flags

if __name__ == '__main__':
    run_valuation()
