import sqlite3
import pandas as pd
import numpy as np
import os
import logging

from src.analytics.ratios import (
    calculate_net_profit_margin, calculate_operating_profit_margin,
    calculate_return_on_equity, calculate_return_on_capital_employed,
    calculate_return_on_assets, calculate_debt_to_equity,
    calculate_interest_coverage, calculate_net_debt, calculate_asset_turnover
)
from src.analytics.cagr import calculate_cagr
from src.analytics.cashflow_kpis import (
    calculate_free_cash_flow, calculate_cfo_quality_score,
    get_cfo_quality_label, calculate_capex_intensity,
    get_capex_intensity_label, calculate_fcf_conversion_rate,
    get_capital_allocation_pattern
)

# Setup logging for edge cases
log_file = 'output/ratio_edge_cases.log'
os.makedirs('output', exist_ok=True)
if os.path.exists(log_file):
    os.remove(log_file)
logging.basicConfig(filename=log_file, level=logging.INFO, format='%(message)s')

def run_engine(db_path='db/nifty100.db'):
    conn = sqlite3.connect(db_path)
    
    # Load required tables
    pl = pd.read_sql('SELECT * FROM profitandloss', conn)
    bs = pd.read_sql('SELECT * FROM balancesheet', conn)
    cf = pd.read_sql('SELECT * FROM cashflow', conn)
    companies = pd.read_sql('SELECT * FROM companies', conn)
    sectors = pd.read_sql('SELECT * FROM sectors', conn)
    
    # Merge datasets
    df = pl.merge(bs, on=['company_id', 'year'], how='outer', suffixes=('', '_bs'))
    df = df.merge(cf, on=['company_id', 'year'], how='outer')
    df = df.merge(sectors[['company_id', 'broad_sector']], on='company_id', how='left')
    
    # Sort for time-series computations (CAGR, rolling avg)
    df = df.sort_values(by=['company_id', 'year']).reset_index(drop=True)
    
    # Prepare lists for new columns
    npm, opm, roe, roce, roa = [], [], [], [], []
    de, high_leverage, icr, icr_lbl, icr_warn = [], [], [], [], []
    net_debt, asset_to = [], []
    fcf, cfo_quality, capex_int, capex_lbl, fcf_conv = [], [], [], [], []
    alloc_patterns = []
    
    cfo_pat_ratios = []

    # Iterate rows for single-year KPIs
    for idx, row in df.iterrows():
        # Profitability
        n = calculate_net_profit_margin(row.get('net_profit'), row.get('sales'))
        o = calculate_operating_profit_margin(row.get('operating_profit'), row.get('sales'))
        
        # Check OPM discrepancy
        if o is not None and pd.notnull(row.get('opm_percentage')):
            diff = abs(o - row['opm_percentage'])
            if diff > 1.0:
                logging.info(f"Anomaly: OPM mismatch >1% for {row['company_id']} ({row['year']}). Computed: {o:.2f}, DB: {row['opm_percentage']} - Category: Data Source Issue")
                
        re = calculate_return_on_equity(row.get('net_profit'), row.get('equity_capital'), row.get('reserves'))
        
        # ROCE
        ebit = None
        if pd.notnull(row.get('profit_before_tax')) and pd.notnull(row.get('interest')):
            ebit = row['profit_before_tax'] + row['interest']
        rc = calculate_return_on_capital_employed(ebit, row.get('equity_capital'), row.get('reserves'), row.get('borrowings'))
        ra = calculate_return_on_assets(row.get('net_profit'), row.get('total_assets'))
        
        # Leverage
        d_to_e = calculate_debt_to_equity(row.get('borrowings'), row.get('equity_capital'), row.get('reserves'))
        is_fin = row.get('broad_sector') == 'Financials'
        hl = True if (d_to_e is not None and d_to_e > 5 and not is_fin) else False
        
        ic = calculate_interest_coverage(row.get('operating_profit'), row.get('other_income'), row.get('interest'))
        ic_lbl = 'Debt Free' if ic is None and row.get('interest') == 0 else None
        ic_w = True if (ic is not None and ic < 1.5) else False
        
        nd = calculate_net_debt(row.get('borrowings'), row.get('investments'))
        ato = calculate_asset_turnover(row.get('sales'), row.get('total_assets'))
        
        # Cash Flow
        fc = calculate_free_cash_flow(row.get('operating_activity'), row.get('investing_activity'))
        cfo_pat = calculate_cfo_quality_score(row.get('operating_activity'), row.get('net_profit'))
        
        cpx = calculate_capex_intensity(row.get('investing_activity'), row.get('sales'))
        cpx_l = get_capex_intensity_label(cpx)
        
        fcv = calculate_fcf_conversion_rate(fc, row.get('operating_profit'))
        
        # Appends
        npm.append(n); opm.append(o); roe.append(re); roce.append(rc); roa.append(ra)
        de.append(d_to_e); high_leverage.append(hl); icr.append(ic); icr_lbl.append(ic_lbl); icr_warn.append(ic_w)
        net_debt.append(nd); asset_to.append(ato)
        fcf.append(fc); cfo_pat_ratios.append(cfo_pat); capex_int.append(cpx); capex_lbl.append(cpx_l); fcf_conv.append(fcv)
        
    df['net_profit_margin_pct'] = npm
    df['operating_profit_margin_pct'] = opm
    df['return_on_equity_pct'] = roe
    df['return_on_capital_employed_pct'] = roce
    df['return_on_assets_pct'] = roa
    df['debt_to_equity'] = de
    df['high_leverage_flag'] = high_leverage
    df['interest_coverage'] = icr
    df['icr_label'] = icr_lbl
    df['icr_warning_flag'] = icr_warn
    df['net_debt_cr'] = net_debt
    df['asset_turnover'] = asset_to
    df['free_cash_flow_cr'] = fcf
    df['capex_intensity_pct'] = capex_int
    df['capex_intensity_label'] = capex_lbl
    df['fcf_conversion_rate_pct'] = fcf_conv
    df['cfo_pat_ratio'] = cfo_pat_ratios # temp
    
    # Rolling/Window Computations
    # 5-yr avg CFO/PAT
    df['cfo_quality_score'] = df.groupby('company_id')['cfo_pat_ratio'].transform(lambda x: x.rolling(5, min_periods=1).mean())
    df['cfo_quality_label'] = df['cfo_quality_score'].apply(get_cfo_quality_label)
    
    # Capital Allocation Output
    cap_alloc = []
    for idx, row in df.iterrows():
        pat = get_capital_allocation_pattern(row.get('operating_activity'), row.get('investing_activity'), row.get('financing_activity'), row.get('cfo_quality_score'))
        cfo_s = '+' if row.get('operating_activity', -1) >= 0 else '-'
        cfi_s = '+' if row.get('investing_activity', -1) >= 0 else '-'
        cff_s = '+' if row.get('financing_activity', -1) >= 0 else '-'
        cap_alloc.append({
            'company_id': row['company_id'],
            'year': row['year'],
            'cfo_sign': cfo_s,
            'cfi_sign': cfi_s,
            'cff_sign': cff_s,
            'pattern_label': pat
        })
    pd.DataFrame(cap_alloc).to_csv('output/capital_allocation.csv', index=False)
    
    # CAGRs
    cagr_cols = ['revenue', 'pat', 'eps']
    val_cols = ['sales', 'net_profit', 'eps']
    for c_prefix, v_col in zip(cagr_cols, val_cols):
        for yrs in [3, 5, 10]:
            cagr_vals, cagr_flags = [], []
            for idx, row in df.iterrows():
                cid = row['company_id']
                yr = row['year']
                # find start row
                start_rows = df[(df['company_id'] == cid) & (df['year'] == yr - yrs)]
                if len(start_rows) == 1:
                    start_val = start_rows.iloc[0][v_col]
                    end_val = row[v_col]
                    if pd.notnull(start_val) and pd.notnull(end_val):
                        cv, cf = calculate_cagr(start_val, end_val, yrs, yrs)
                        cagr_vals.append(cv)
                        cagr_flags.append(cf)
                        continue
                cagr_vals.append(None)
                cagr_flags.append('INSUFFICIENT')
            df[f'{c_prefix}_cagr_{yrs}yr'] = cagr_vals
            df[f'{c_prefix}_cagr_{yrs}yr_flag'] = cagr_flags

    # Cross-check ROCE/ROE with companies table
    # Log anomaly if ROCE diff > 5%
    for idx, row in df.iterrows():
        cid = row['company_id']
        comp_match = companies[companies['id'] == cid]
        if len(comp_match) > 0:
            c_roce = comp_match.iloc[0]['roce_percentage']
            c_roe = comp_match.iloc[0]['roe_percentage']
            if pd.notnull(row['return_on_capital_employed_pct']) and pd.notnull(c_roce):
                if abs(row['return_on_capital_employed_pct'] - c_roce) > 5.0:
                    logging.info(f"Anomaly: ROCE >5% diff for {cid} ({row['year']}). Computed: {row['return_on_capital_employed_pct']:.2f}, DB: {c_roce} - Category: Formula Discrepancy")
            if pd.notnull(row['return_on_equity_pct']) and pd.notnull(c_roe):
                if abs(row['return_on_equity_pct'] - c_roe) > 5.0:
                    logging.info(f"Anomaly: ROE >5% diff for {cid} ({row['year']}). Computed: {row['return_on_equity_pct']:.2f}, DB: {c_roe} - Category: Formula Discrepancy")

    # Prepare final columns for financial_ratios table
    # Drop existing table and recreate it
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS financial_ratios;")
    
    # Re-run schema (which has the updated financial_ratios table)
    with open('db/schema.sql', 'r') as f:
        schema_sql = f.read()
    conn.executescript(schema_sql)
    
    # We need to maintain other basic metrics from existing financial_ratios.xlsx like eps, book_value_per_share, etc.
    # In df we already have 'eps'. We can join financial_ratios raw data to get book_value_per_share etc if missing, 
    # but let's just grab existing financial_ratios data and merge.
    existing_fr = pd.read_excel('supporting datasets-/supporting datasets/financial_ratios.xlsx')
    from src.etl.normaliser import normalize_year
    existing_fr['year'] = existing_fr['year'].apply(normalize_year).astype('Int64')
    df['year'] = df['year'].astype('Int64')
    
    # Use existing columns for things we didn't calculate: book_value_per_share, dividend_payout_ratio_pct, total_debt_cr, cash_from_operations_cr
    df = df.merge(existing_fr[['company_id', 'year', 'book_value_per_share', 'dividend_payout_ratio_pct', 'total_debt_cr', 'cash_from_operations_cr']], 
                  on=['company_id', 'year'], how='left')
    
    df['earnings_per_share'] = df['eps']
    df['capex_cr'] = df['investing_activity']
    df['composite_quality_score'] = None # Placeholder if needed
    
    out_cols = [
        'company_id', 'year', 'net_profit_margin_pct', 'operating_profit_margin_pct', 
        'return_on_equity_pct', 'return_on_capital_employed_pct', 'return_on_assets_pct',
        'debt_to_equity', 'high_leverage_flag', 'interest_coverage', 'icr_label', 'icr_warning_flag',
        'net_debt_cr', 'asset_turnover', 'free_cash_flow_cr', 'capex_cr', 'capex_intensity_pct',
        'capex_intensity_label', 'fcf_conversion_rate_pct', 'cfo_quality_score', 'cfo_quality_label',
        'revenue_cagr_3yr', 'revenue_cagr_3yr_flag', 'revenue_cagr_5yr', 'revenue_cagr_5yr_flag',
        'revenue_cagr_10yr', 'revenue_cagr_10yr_flag', 'pat_cagr_3yr', 'pat_cagr_3yr_flag',
        'pat_cagr_5yr', 'pat_cagr_5yr_flag', 'pat_cagr_10yr', 'pat_cagr_10yr_flag',
        'eps_cagr_3yr', 'eps_cagr_3yr_flag', 'eps_cagr_5yr', 'eps_cagr_5yr_flag',
        'eps_cagr_10yr', 'eps_cagr_10yr_flag', 'earnings_per_share', 'book_value_per_share',
        'dividend_payout_ratio_pct', 'total_debt_cr', 'cash_from_operations_cr', 'composite_quality_score'
    ]
    
    # We might have rows in df that aren't real years or are TTM, clean them up
    df = df.dropna(subset=['year'])
    
    final_df = df[out_cols]
    
    # Write to SQLite
    final_df.to_sql('financial_ratios', conn, if_exists='append', index=False)
    
    print(f"Computed KPIs for {len(final_df)} rows and inserted into financial_ratios.")
    conn.close()

if __name__ == '__main__':
    run_engine()
