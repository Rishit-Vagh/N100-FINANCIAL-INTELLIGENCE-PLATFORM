import sqlite3
import pandas as pd
import numpy as np
import os
import matplotlib.pyplot as plt

def run_peer_engine():
    conn = sqlite3.connect('db/nifty100.db')
    
    # 1. Update SQLite schema for peer_percentiles
    with open('db/schema.sql', 'r') as f:
        schema_sql = f.read()
    conn.executescript(schema_sql)
    
    # Load peer_groups
    # Note: earlier we imported peer_groups.xlsx to the DB in sprint 1, let's use the DB
    # wait, the DB table is peer_groups. Let's see if it's there
    try:
        pg = pd.read_sql("SELECT * FROM peer_groups", conn)
    except:
        pg = pd.read_excel('supporting datasets-/supporting datasets/peer_groups.xlsx')
    
    # We want latest year for each company
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year
        FROM financial_ratios
        GROUP BY company_id
    )
    SELECT f.*, c.company_name
    FROM financial_ratios f
    JOIN LatestYear ly ON f.company_id = ly.company_id AND f.year = ly.max_year
    JOIN companies c ON f.company_id = c.id
    """
    fr = pd.read_sql(query, conn)
    
    # Merge peer groups
    df = fr.merge(pg[['company_id', 'peer_group_name', 'is_benchmark']], on='company_id', how='left')
    
    # Check for companies with no peer group
    no_peer = df[df['peer_group_name'].isnull()]
    for cid in no_peer['company_id']:
        print(f"No peer group assigned for {cid}")
        
    # We drop them from peer percentiles
    df_peer = df.dropna(subset=['peer_group_name']).copy()
    
    metrics = {
        'return_on_equity_pct': 'ROE',
        'return_on_capital_employed_pct': 'ROCE',
        'net_profit_margin_pct': 'NPM',
        'debt_to_equity': 'D/E',
        'free_cash_flow_cr': 'FCF',
        'pat_cagr_5yr': 'PAT CAGR 5yr',
        'revenue_cagr_5yr': 'Revenue CAGR 5yr',
        'eps_cagr_5yr': 'EPS CAGR 5yr',
        'interest_coverage': 'Interest Coverage',
        'asset_turnover': 'Asset Turnover'
    }
    
    # Calculate Percentile Ranks
    percentiles_records = []
    
    for metric_col, metric_name in metrics.items():
        if metric_col == 'debt_to_equity':
            # Inverse ranking: lower D/E is better
            # We rank ascending (lower values get lower rank, meaning they are lower percentiles natively in pandas)
            # wait, if lower D/E is better, then D/E=0 should be 100th percentile.
            # rank(pct=True, ascending=False) gives 1.0 to the highest value. So ascending=True gives 1.0 to the lowest value? 
            # No. rank(pct=True) gives 1.0 to the max. If we do rank(pct=True, ascending=False), max gets lowest rank (closest to 0).
            # So lower values get higher pct. Let's test: [0.1, 0.5, 2.0]. rank(pct=True, ascending=False) => 2.0 gets 0.33, 0.5 gets 0.66, 0.1 gets 1.0. Correct.
            pcts = df_peer.groupby('peer_group_name')[metric_col].rank(pct=True, ascending=False)
        else:
            pcts = df_peer.groupby('peer_group_name')[metric_col].rank(pct=True)
            
        df_peer[f'{metric_col}_rank'] = pcts
        
        # Populate records for SQLite
        for idx, row in df_peer.iterrows():
            if pd.notnull(row[metric_col]):
                percentiles_records.append({
                    'company_id': row['company_id'],
                    'peer_group_name': row['peer_group_name'],
                    'metric': metric_name,
                    'value': row[metric_col],
                    'percentile_rank': row[f'{metric_col}_rank'],
                    'year': row['year']
                })
                
    # Write to SQLite
    pct_df = pd.DataFrame(percentiles_records)
    conn.execute("DELETE FROM peer_percentiles") # Clear old records
    pct_df.to_sql('peer_percentiles', conn, if_exists='append', index=False)
    
    # ----------------------------------------------------
    # Day 20: Generate Excel Report
    # ----------------------------------------------------
    with pd.ExcelWriter('output/peer_comparison.xlsx', engine='openpyxl') as writer:
        for pg_name, group_df in df_peer.groupby('peer_group_name'):
            # Prepare sheet dataframe
            out_cols = ['company_id', 'company_name', 'is_benchmark']
            for col in metrics.keys():
                out_cols.append(col)
                out_cols.append(f'{col}_rank')
                
            sheet_df = group_df[out_cols].copy()
            
            # Summary row for median
            medians = sheet_df.median(numeric_only=True)
            medians['company_id'] = 'MEDIAN'
            medians['company_name'] = 'Median'
            sheet_df = pd.concat([sheet_df, pd.DataFrame([medians])], ignore_index=True)
            
            sheet_df.to_excel(writer, sheet_name=pg_name[:31], index=False)
            
            worksheet = writer.sheets[pg_name[:31]]
            from openpyxl.styles import PatternFill
            green = PatternFill(start_color='00FF00', end_color='00FF00', fill_type='solid')
            yellow = PatternFill(start_color='FFFF00', end_color='FFFF00', fill_type='solid')
            red = PatternFill(start_color='FF0000', end_color='FF0000', fill_type='solid')
            gold = PatternFill(start_color='FFD700', end_color='FFD700', fill_type='solid')
            
            # Color code
            col_idx = {c: i+1 for i, c in enumerate(sheet_df.columns)}
            
            for row_num, row_data in enumerate(sheet_df.itertuples(index=False), 2):
                # Highlight benchmark row
                if getattr(row_data, 'is_benchmark') == 1:
                    for c in range(1, len(sheet_df.columns) + 1):
                        worksheet.cell(row=row_num, column=c).fill = gold
                
                # Highlight ranks
                for col in metrics.keys():
                    rank_col = f'{col}_rank'
                    rank_val = getattr(row_data, rank_col)
                    if pd.notnull(rank_val):
                        cell = worksheet.cell(row=row_num, column=col_idx[rank_col])
                        if rank_val >= 0.75:
                            cell.fill = green
                        elif rank_val <= 0.25:
                            cell.fill = red
                        else:
                            cell.fill = yellow
                            
    # ----------------------------------------------------
    # Day 19: Radar Charts
    # ----------------------------------------------------
    # 8 axes: ROE, ROCE, NPM, D/E, FCF score, PAT CAGR 5yr, Revenue CAGR 5yr, Composite Score
    # We will use the Percentile Ranks for 8 axes to make it uniform (0 to 1).
    # Since Composite Score and FCF score aren't in the 10 metrics we just ranked, we will rank them here.
    
    df_peer['composite_score_rank'] = df_peer.groupby('peer_group_name')['composite_quality_score'].rank(pct=True)
    df_peer['fcf_score_rank'] = df_peer.groupby('peer_group_name')['cfo_quality_score'].rank(pct=True)
    
    radar_metrics = {
        'return_on_equity_pct_rank': 'ROE',
        'return_on_capital_employed_pct_rank': 'ROCE',
        'net_profit_margin_pct_rank': 'NPM',
        'debt_to_equity_rank': 'D/E',
        'fcf_score_rank': 'FCF Score',
        'pat_cagr_5yr_rank': 'PAT CAGR',
        'revenue_cagr_5yr_rank': 'Rev CAGR',
        'composite_score_rank': 'Composite'
    }
    
    labels = list(radar_metrics.values())
    num_vars = len(labels)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1] # close loop
    
    for pg_name, group_df in df_peer.groupby('peer_group_name'):
        # compute peer average for these rank columns (should be ~0.5 but let's take exact mean)
        peer_avg = []
        for col in radar_metrics.keys():
            peer_avg.append(group_df[col].mean())
        peer_avg += peer_avg[:1]
        
        for idx, row in group_df.iterrows():
            cid = row['company_id']
            values = []
            for col in radar_metrics.keys():
                val = row[col] if pd.notnull(row[col]) else 0
                values.append(val)
            values += values[:1]
            
            fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
            
            # Draw one axe per variable + add labels
            plt.xticks(angles[:-1], labels)
            
            # Peer Average (Dashed Outline)
            ax.plot(angles, peer_avg, color='grey', linewidth=2, linestyle='dashed', label='Peer Avg')
            
            # Company Polygon
            ax.plot(angles, values, color='blue', linewidth=2, label=cid)
            ax.fill(angles, values, color='blue', alpha=0.25)
            
            plt.title(f"{cid} vs {pg_name}")
            plt.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
            
            plt.tight_layout()
            plt.savefig(f"reports/radar_charts/{cid}_radar.png")
            plt.close()
            
    conn.close()

if __name__ == '__main__':
    run_peer_engine()
