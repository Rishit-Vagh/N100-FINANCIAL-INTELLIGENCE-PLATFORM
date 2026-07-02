import sqlite3
import pandas as pd
import os

def verify_sprint2():
    print("--- SPRINT 2 VERIFICATION ---\n")
    
    conn = sqlite3.connect('db/nifty100.db')
    
    print("1. DAY 12: financial_ratios Row Count")
    count = conn.execute("SELECT COUNT(*) FROM financial_ratios").fetchone()[0]
    print(f"Total Rows: {count} (Expected: >= 1100)\n")
    
    print("2. DAY 14: Screener Preview (ROE > 15%, D/E < 1, Year = 2024)")
    screener_df = pd.read_sql("SELECT company_id, return_on_equity_pct, debt_to_equity FROM financial_ratios WHERE return_on_equity_pct > 15 AND debt_to_equity < 1 AND year = 2024 LIMIT 5", conn)
    screener_count = conn.execute("SELECT COUNT(DISTINCT company_id) FROM financial_ratios WHERE return_on_equity_pct > 15 AND debt_to_equity < 1 AND year = 2024").fetchone()[0]
    print(f"Total Companies Found: {screener_count} (Expected: 15 to 50)")
    print("Sample output:")
    print(screener_df.to_string(index=False), "\n")
    
    print("3. DAY 13: Bank ROCE Carve-out & Leverage Flag")
    # Join with sectors to get a Financials company
    bank_df = pd.read_sql("""
        SELECT f.company_id, f.debt_to_equity, f.high_leverage_flag, s.broad_sector 
        FROM financial_ratios f 
        JOIN sectors s ON f.company_id = s.company_id 
        WHERE s.broad_sector = 'Financials' AND f.debt_to_equity > 5 
        LIMIT 1
    """, conn)
    print(f"Bank with D/E > 5 but flag suppressed:\n{bank_df.to_string(index=False)}\n")
    
    print("4. DAY 11: Capital Allocation Patterns")
    if os.path.exists('output/capital_allocation.csv'):
        cap_df = pd.read_csv('output/capital_allocation.csv').head(5)
        print("Sample of capital_allocation.csv:")
        print(cap_df.to_string(index=False), "\n")
    else:
        print("ERROR: capital_allocation.csv not found!\n")
        
    print("5. DAY 12: Manual Spot Check (3 Companies with Computed KPIs)")
    spot_df = pd.read_sql("""
        SELECT company_id, year, return_on_equity_pct, revenue_cagr_5yr, cfo_quality_label, fcf_conversion_rate_pct
        FROM financial_ratios 
        WHERE company_id IN ('TCS', 'RELIANCE', 'HDFCBANK') AND year = 2024
    """, conn)
    print("Computed KPIs Spot-Check:")
    print(spot_df.to_string(index=False), "\n")
    
    print("6. DAY 13: Edge Cases Log")
    if os.path.exists('output/ratio_edge_cases.log'):
        with open('output/ratio_edge_cases.log', 'r') as f:
            lines = [next(f) for _ in range(5)]
        print("Sample of ratio_edge_cases.log:")
        for line in lines:
            print(line.strip())
        print()
    else:
        print("ERROR: ratio_edge_cases.log not found!\n")

    conn.close()

if __name__ == '__main__':
    verify_sprint2()
