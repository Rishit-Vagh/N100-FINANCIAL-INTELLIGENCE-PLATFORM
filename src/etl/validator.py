import pandas as pd
import numpy as np
import os
import csv
from src.etl.loader import load_data

def validate_data(data_dir='.'):
    print("Loading data for validation...")
    dfs, _ = load_data(data_dir)
    failures = []

    def log_failure(table, rule_id, row_id, issue, severity):
        failures.append({
            'table': table,
            'rule_id': rule_id,
            'row_id': row_id,
            'issue': issue,
            'severity': severity
        })

    print("Running Data Quality Rules...")

    # DQ-01: PK uniqueness (id column) [CRITICAL]
    for table_name, df in dfs.items():
        if 'id' in df.columns:
            duplicates = df[df.duplicated('id')]
            for _, row in duplicates.iterrows():
                log_failure(table_name, 'DQ-01', row['id'], 'Duplicate Primary Key', 'CRITICAL')

    # DQ-02: (company_id, year) PK uniqueness [CRITICAL]
    for table_name, df in dfs.items():
        if 'company_id' in df.columns and 'year' in df.columns:
            duplicates = df[df.duplicated(['company_id', 'year'])]
            for _, row in duplicates.iterrows():
                log_failure(table_name, 'DQ-02', row.get('id', 'N/A'), f"Duplicate (company_id, year): ({row['company_id']}, {row['year']})", 'CRITICAL')

    # DQ-03: FK integrity (company_id exists in companies) [CRITICAL]
    companies_df = dfs.get('companies')
    if companies_df is not None:
        valid_company_ids = set(companies_df['id'].dropna())
        for table_name, df in dfs.items():
            if table_name != 'companies' and 'company_id' in df.columns:
                invalid_fks = df[~df['company_id'].isin(valid_company_ids) & df['company_id'].notna()]
                for _, row in invalid_fks.iterrows():
                    log_failure(table_name, 'DQ-03', row.get('id', 'N/A'), f"Invalid Foreign Key company_id: {row['company_id']}", 'CRITICAL')

    # DQ-04: Balance Sheet balance (total_assets vs total_liabilities diff < 1%) [WARNING]
    bs_df = dfs.get('balancesheet')
    if bs_df is not None:
        for _, row in bs_df.iterrows():
            assets = row.get('total_assets', 0)
            liabilities = row.get('total_liabilities', 0)
            if pd.notna(assets) and pd.notna(liabilities) and assets != 0:
                diff_pct = abs(assets - liabilities) / assets
                if diff_pct > 0.01:
                    log_failure('balancesheet', 'DQ-04', row.get('id', 'N/A'), f"BS unbalanced: Assets {assets}, Liabilities {liabilities}", 'WARNING')

    # DQ-05: OPM cross-check (calculated vs reported) [WARNING]
    pl_df = dfs.get('profitandloss')
    if pl_df is not None:
        for _, row in pl_df.iterrows():
            sales = row.get('sales', 0)
            op = row.get('operating_profit', 0)
            reported_opm = row.get('opm_percentage')
            if pd.notna(sales) and sales > 0 and pd.notna(op) and pd.notna(reported_opm):
                calc_opm = (op / sales) * 100
                if abs(calc_opm - reported_opm) > 2.0: # Allow small rounding diff
                    log_failure('profitandloss', 'DQ-05', row.get('id', 'N/A'), f"OPM mismatch: calc {calc_opm:.2f}%, reported {reported_opm}%", 'WARNING')

    # DQ-06: Positive sales [WARNING]
    if pl_df is not None:
        invalid_sales = pl_df[pl_df['sales'] < 0]
        for _, row in invalid_sales.iterrows():
            log_failure('profitandloss', 'DQ-06', row.get('id', 'N/A'), f"Negative sales: {row['sales']}", 'WARNING')

    # DQ-07: Net cash flow match [WARNING]
    cf_df = dfs.get('cashflow')
    if cf_df is not None:
        for _, row in cf_df.iterrows():
            op_act = row.get('operating_activity', 0) or 0
            inv_act = row.get('investing_activity', 0) or 0
            fin_act = row.get('financing_activity', 0) or 0
            reported_net = row.get('net_cash_flow', 0) or 0
            calc_net = op_act + inv_act + fin_act
            if abs(calc_net - reported_net) > 5.0: # arbitrary tolerance
                log_failure('cashflow', 'DQ-07', row.get('id', 'N/A'), f"Net Cash Flow mismatch: calc {calc_net}, reported {reported_net}", 'WARNING')

    # DQ-08: Tax rate reasonable (< 100%, > -50%) [WARNING]
    if pl_df is not None:
        invalid_tax = pl_df[(pl_df['tax_percentage'] > 100) | (pl_df['tax_percentage'] < -50)]
        for _, row in invalid_tax.iterrows():
            log_failure('profitandloss', 'DQ-08', row.get('id', 'N/A'), f"Unreasonable tax rate: {row['tax_percentage']}%", 'WARNING')

    # DQ-09: Dividend cap (payout ratio typically <= 200%) [WARNING]
    if pl_df is not None:
        invalid_div = pl_df[pl_df['dividend_payout'] > 200]
        for _, row in invalid_div.iterrows():
            log_failure('profitandloss', 'DQ-09', row.get('id', 'N/A'), f"High dividend payout: {row['dividend_payout']}%", 'WARNING')

    # DQ-10: URL validation [WARNING]
    if companies_df is not None:
        for _, row in companies_df.iterrows():
            url = str(row.get('website', ''))
            if url and url != 'nan' and not url.startswith('http'):
                log_failure('companies', 'DQ-10', row.get('id', 'N/A'), f"Invalid website URL: {url}", 'WARNING')

    # DQ-11: EPS sign matches Net Profit sign [WARNING]
    if pl_df is not None:
        for _, row in pl_df.iterrows():
            np_val = row.get('net_profit', 0)
            eps_val = row.get('eps', 0)
            if pd.notna(np_val) and pd.notna(eps_val):
                if (np_val > 0 and eps_val < 0) or (np_val < 0 and eps_val > 0):
                    log_failure('profitandloss', 'DQ-11', row.get('id', 'N/A'), f"EPS sign mismatch: NP={np_val}, EPS={eps_val}", 'WARNING')

    # DQ-12: Profile links valid [WARNING]
    if companies_df is not None:
        for _, row in companies_df.iterrows():
            nse = str(row.get('nse_profile', ''))
            bse = str(row.get('bse_profile', ''))
            if (nse != 'nan' and nse and not nse.startswith('http')) or (bse != 'nan' and bse and not bse.startswith('http')):
                log_failure('companies', 'DQ-12', row.get('id', 'N/A'), f"Invalid NSE/BSE profile link", 'WARNING')

    # DQ-13: Year coverage < 5 years [WARNING]
    if pl_df is not None:
        year_counts = pl_df.groupby('company_id')['year'].nunique()
        low_coverage = year_counts[year_counts < 5]
        for comp_id, count in low_coverage.items():
            log_failure('profitandloss', 'DQ-13', comp_id, f"Low year coverage: {count} years", 'WARNING')

    # DQ-14: EPS non-null check [CRITICAL]
    if pl_df is not None:
        null_eps = pl_df[pl_df['eps'].isna()]
        for _, row in null_eps.iterrows():
            log_failure('profitandloss', 'DQ-14', row.get('id', 'N/A'), f"Null EPS value", 'CRITICAL')

    # DQ-15: Company name non-null check [CRITICAL]
    if companies_df is not None:
        null_names = companies_df[companies_df['company_name'].isna()]
        for _, row in null_names.iterrows():
            log_failure('companies', 'DQ-15', row.get('id', 'N/A'), f"Null company name", 'CRITICAL')

    # DQ-16: No negative values in total_assets [CRITICAL]
    if bs_df is not None:
        neg_assets = bs_df[bs_df['total_assets'] < 0]
        for _, row in neg_assets.iterrows():
            log_failure('balancesheet', 'DQ-16', row.get('id', 'N/A'), f"Negative total_assets: {row['total_assets']}", 'CRITICAL')

    # Write output
    output_dir = os.path.join(data_dir, 'output')
    os.makedirs(output_dir, exist_ok=True)
    out_file = os.path.join(output_dir, 'validation_failures.csv')
    
    with open(out_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['table', 'rule_id', 'row_id', 'issue', 'severity'])
        writer.writeheader()
        writer.writerows(failures)

    print(f"Validation complete. Found {len(failures)} issues. Written to {out_file}.")

if __name__ == '__main__':
    validate_data()
