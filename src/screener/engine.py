import sqlite3
import pandas as pd
import numpy as np
import yaml
import os

def apply_winsorization_and_scale(series):
    if series.isnull().all():
        return pd.Series(50, index=series.index) # Default to 50 if all null
    p10 = series.quantile(0.10)
    p90 = series.quantile(0.90)
    if p10 == p90:
        return pd.Series(50, index=series.index)
    
    clipped = series.clip(lower=p10, upper=p90)
    scaled = (clipped - p10) / (p90 - p10) * 100
    return scaled

def compute_composite_score(df):
    # We need: ROE, ROCE, NPM, FCF CAGR (or FCF Conversion if FCF CAGR is missing), CFO/PAT, FCF Pos, Rev CAGR, PAT CAGR, D/E, ICR
    
    # Pre-process inverse metrics (D/E: lower is better, so we invert it for scoring)
    # Actually, scaling handles it if we just multiply by -1 before scaling
    
    scores = pd.DataFrame(index=df.index)
    
    grouped = df.groupby('broad_sector')
    
    def scale_metric(col, inverse=False):
        return grouped[col].transform(
            lambda x: apply_winsorization_and_scale(-x if inverse else x)
        )
    
    # 35% Profitability: ROE (15%), ROCE (10%), NPM (10%)
    roe_score = scale_metric('return_on_equity_pct')
    roce_score = scale_metric('return_on_capital_employed_pct')
    npm_score = scale_metric('net_profit_margin_pct')
    profitability = (roe_score * 0.15) + (roce_score * 0.10) + (npm_score * 0.10)
    
    # 30% Cash Quality: FCF Conversion/CAGR 15%, CFO/PAT 10%, FCF Pos 5%
    # Using fcf_conversion_rate_pct as proxy if FCF CAGR wasn't computed in DB
    fcf_cagr_score = scale_metric('fcf_conversion_rate_pct')
    cfo_pat_score = scale_metric('cfo_quality_score')
    fcf_pos_score = df['free_cash_flow_cr'].apply(lambda x: 100 if x > 0 else 0) * 0.05
    cash_quality = (fcf_cagr_score * 0.15) + (cfo_pat_score * 0.10) + fcf_pos_score
    
    # 20% Growth: Rev CAGR 10%, PAT CAGR 10%
    rev_cagr_score = scale_metric('revenue_cagr_5yr')
    pat_cagr_score = scale_metric('pat_cagr_5yr')
    growth = (rev_cagr_score * 0.10) + (pat_cagr_score * 0.10)
    
    # 15% Leverage: D/E (inverse) 10%, ICR 5%
    de_score = scale_metric('debt_to_equity', inverse=True)
    
    # ICR exception: 'Debt Free' is infinity
    # We map 'Debt Free' to a high number for scoring
    temp_icr = df['interest_coverage'].copy()
    temp_icr[df['icr_label'] == 'Debt Free'] = 9999
    
    # Re-apply transform manually for this temp_icr
    df['temp_icr'] = temp_icr
    icr_score = scale_metric('temp_icr')
    
    leverage = (de_score * 0.10) + (icr_score * 0.05)
    
    # Composite score
    df['composite_quality_score'] = (profitability + cash_quality + growth + leverage) * (100 / 95) # scaled to 100
    # cap to 100
    df['composite_quality_score'] = df['composite_quality_score'].clip(upper=100.0, lower=0.0)
    
    return df

def run_screener():
    with open('config/screener_config.yaml', 'r') as f:
        config = yaml.safe_load(f)
        
    conn = sqlite3.connect('db/nifty100.db')
    
    # We want latest year for each company. Instead of hardcoding 2024, we find max year per company
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year
        FROM financial_ratios
        GROUP BY company_id
    )
    SELECT f.*, m.pe_ratio, m.pb_ratio, m.dividend_yield_pct, m.market_cap_crore,
           p.sales, p.net_profit, s.broad_sector
    FROM financial_ratios f
    JOIN LatestYear ly ON f.company_id = ly.company_id AND f.year = ly.max_year
    LEFT JOIN market_cap m ON f.company_id = m.company_id AND f.year = m.year
    LEFT JOIN profitandloss p ON f.company_id = p.company_id AND f.year = p.year
    LEFT JOIN sectors s ON f.company_id = s.company_id
    """
    df = pd.read_sql(query, conn)
    
    # We also need previous year D/E to check "D/E declining YoY"
    prev_de_query = """
    SELECT company_id, year, debt_to_equity as prev_de
    FROM financial_ratios
    """
    prev_de_df = pd.read_sql(prev_de_query, conn)
    # create prev_year column in df to merge
    df['prev_year'] = df['year'] - 1
    df = df.merge(prev_de_df, left_on=['company_id', 'prev_year'], right_on=['company_id', 'year'], how='left', suffixes=('', '_drop'))
    
    df = compute_composite_score(df)
    
    # Generate Excel output
    with pd.ExcelWriter('output/screener_output.xlsx', engine='openpyxl') as writer:
        from openpyxl.styles import PatternFill
        green_fill = PatternFill(start_color='00FF00', end_color='00FF00', fill_type='solid')
        
        for preset_name, rules in config['presets'].items():
            mask = pd.Series(True, index=df.index)
            
            for rule, threshold in rules.items():
                if rule == 'roe_min':
                    mask &= (df['return_on_equity_pct'] > threshold)
                elif rule == 'de_max':
                    # Skip for Financials
                    rule_mask = (df['debt_to_equity'] < threshold) | (df['broad_sector'] == 'Financials')
                    mask &= rule_mask
                elif rule == 'fcf_min':
                    mask &= (df['free_cash_flow_cr'] > threshold)
                elif rule == 'revenue_cagr_5yr_min':
                    mask &= (df['revenue_cagr_5yr'] > threshold)
                elif rule == 'pe_max':
                    mask &= (df['pe_ratio'] < threshold)
                elif rule == 'pb_max':
                    mask &= (df['pb_ratio'] < threshold)
                elif rule == 'dividend_yield_min':
                    mask &= (df['dividend_yield_pct'] > threshold)
                elif rule == 'pat_cagr_5yr_min':
                    mask &= (df['pat_cagr_5yr'] > threshold)
                elif rule == 'dividend_payout_max':
                    mask &= (df['dividend_payout_ratio_pct'] < threshold)
                elif rule == 'sales_min':
                    mask &= (df['sales'] > threshold)
                elif rule == 'revenue_cagr_3yr_min':
                    mask &= (df['revenue_cagr_3yr'] > threshold)
                elif rule == 'de_declining':
                    mask &= (df['debt_to_equity'] < df['prev_de'])
                    
            filtered_df = df[mask].sort_values('composite_quality_score', ascending=False)
            
            # Select 20 KPIs to output
            out_cols = [
                'company_id', 'broad_sector', 'composite_quality_score',
                'return_on_equity_pct', 'return_on_capital_employed_pct', 'net_profit_margin_pct',
                'debt_to_equity', 'interest_coverage', 'free_cash_flow_cr', 'cfo_quality_score',
                'revenue_cagr_5yr', 'pat_cagr_5yr', 'eps_cagr_5yr',
                'pe_ratio', 'pb_ratio', 'dividend_yield_pct', 'dividend_payout_ratio_pct',
                'market_cap_crore', 'sales', 'net_profit'
            ]
            
            # We must write the dataframe to create the sheet first
            filtered_df[out_cols].to_excel(writer, sheet_name=preset_name[:31], index=False)
            
            # Apply color coding to the Excel sheet
            worksheet = writer.sheets[preset_name[:31]]
            
            # Create a mapping from rule to column name
            rule_to_col = {
                'roe_min': 'return_on_equity_pct',
                'de_max': 'debt_to_equity',
                'fcf_min': 'free_cash_flow_cr',
                'revenue_cagr_5yr_min': 'revenue_cagr_5yr',
                'pe_max': 'pe_ratio',
                'pb_max': 'pb_ratio',
                'dividend_yield_min': 'dividend_yield_pct',
                'pat_cagr_5yr_min': 'pat_cagr_5yr',
                'dividend_payout_max': 'dividend_payout_ratio_pct',
                'sales_min': 'sales',
                'revenue_cagr_3yr_min': 'revenue_cagr_3yr',
                'de_declining': 'debt_to_equity' # custom logic
            }
            
            # Get column indices
            col_idx = {col: idx + 1 for idx, col in enumerate(out_cols)}
            
            for row_idx in range(2, len(filtered_df) + 2):
                for rule, threshold in rules.items():
                    col_name = rule_to_col.get(rule)
                    if col_name and col_name in col_idx:
                        c_idx = col_idx[col_name]
                        cell = worksheet.cell(row=row_idx, column=c_idx)
                        # We color it green since they all passed the filter to be in this sheet
                        cell.fill = green_fill
            
    conn.close()

if __name__ == '__main__':
    run_screener()
