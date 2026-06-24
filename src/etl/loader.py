import pandas as pd
import os
import sqlite3
import csv
from src.etl.normaliser import normalize_year, normalize_ticker

CORE_FILES = [
    'companies.xlsx',
    'profitandloss.xlsx',
    'balancesheet.xlsx',
    'cashflow.xlsx',
    'analysis.xlsx',
    'documents.xlsx',
    'prosandcons.xlsx'
]

SUPPLEMENTARY_FILES = [
    'financial_ratios.xlsx',
    'market_cap.xlsx',
    'peer_groups.xlsx',
    'sectors.xlsx',
    'stock_prices.xlsx'
]

def clean_data(df, table_name):
    """
    Applies deduplication to fix 'loader bugs' from the raw data.
    """
    initial_len = len(df)
    
    # Clean PKs and duplicates
    if table_name == 'companies':
        df = df.drop_duplicates(subset=['id'], keep='first')
        df = df.dropna(subset=['id'])
    else:
        if 'company_id' in df.columns and 'year' in df.columns:
            # For time series data, company_id + year should be unique
            df = df.drop_duplicates(subset=['company_id', 'year'], keep='first')
        elif 'company_id' in df.columns and 'date' in df.columns:
            # For stock prices
            df = df.drop_duplicates(subset=['company_id', 'date'], keep='first')
        else:
            # Fallback
            df = df.drop_duplicates(subset=['id'], keep='first')
            
    rejections = initial_len - len(df)
    return df, rejections

def load_data(data_dir='.'):
    """
    Loads all Excel files into a dictionary of DataFrames.
    Applies normalization to 'year' and 'ticker' columns.
    """
    dataframes = {}
    rejections = {}
    
    # Load core files (require skiprows=1)
    for file in CORE_FILES:
        filepath = os.path.join(data_dir, file)
        if os.path.exists(filepath):
            df = pd.read_excel(filepath, skiprows=1)
            
            # Apply normalisations
            if 'year' in df.columns:
                df['year'] = df['year'].apply(normalize_year).astype('Int64')
            if 'Year' in df.columns:
                df['Year'] = df['Year'].apply(normalize_year).astype('Int64')
                df.rename(columns={'Year': 'year'}, inplace=True)
                
            if 'company_id' in df.columns:
                df['company_id'] = df['company_id'].apply(normalize_ticker)
            if file == 'companies.xlsx' and 'id' in df.columns:
                df['id'] = df['id'].apply(normalize_ticker)
                
            table_name = file.replace('.xlsx', '')
            df, rej = clean_data(df, table_name)
            dataframes[table_name] = df
            rejections[table_name] = rej
            
    # Load supplementary files (in supporting datasets-/supporting datasets)
    supp_dir = os.path.join(data_dir, 'supporting datasets-', 'supporting datasets')
    for file in SUPPLEMENTARY_FILES:
        filepath = os.path.join(supp_dir, file)
        if os.path.exists(filepath):
            df = pd.read_excel(filepath)
            
            # Apply normalisations
            if 'year' in df.columns:
                df['year'] = df['year'].apply(normalize_year).astype('Int64')
                
            if 'company_id' in df.columns:
                df['company_id'] = df['company_id'].apply(normalize_ticker)
                
            table_name = file.replace('.xlsx', '')
            df, rej = clean_data(df, table_name)
            dataframes[table_name] = df
            rejections[table_name] = rej
            
    return dataframes, rejections

def init_db(db_path, schema_path):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    with open(schema_path, 'r') as f:
        schema_sql = f.read()
    conn.executescript(schema_sql)
    return conn

def load_to_db(data_dir='.', db_path='db/nifty100.db', schema_path='db/schema.sql'):
    print("Loading data from Excel files...")
    dfs, rejections = load_data(data_dir)
    
    print(f"Initializing database at {db_path}...")
    conn = init_db(db_path, schema_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    audit_records = []
    
    # Load order: companies first to satisfy foreign keys
    load_order = ['companies'] + [t for t in dfs.keys() if t != 'companies']
    
    # Filter out invalid company_ids to prevent FK errors
    if 'companies' in dfs:
        valid_company_ids = set(dfs['companies']['id'].dropna())
        for table in load_order:
            if table != 'companies' and table in dfs and 'company_id' in dfs[table].columns:
                initial_len = len(dfs[table])
                dfs[table] = dfs[table][dfs[table]['company_id'].isin(valid_company_ids)]
                rejected = initial_len - len(dfs[table])
                if rejected > 0:
                    rejections[table] = rejections.get(table, 0) + rejected
                    print(f"Filtered {rejected} rows from {table} due to invalid company_id")
                    
    for table in load_order:
        if table in dfs:
            df = dfs[table]
            print(f"Loading {table} ({len(df)} rows)...")
            
            # Use pandas to_sql
            df.to_sql(table, conn, if_exists='append', index=False)
            
            audit_records.append({
                'table': table,
                'rows_inserted': len(df),
                'rejections': rejections.get(table, 0)
            })

    # Generate Audit Report
    output_dir = os.path.join(data_dir, 'output')
    os.makedirs(output_dir, exist_ok=True)
    audit_file = os.path.join(output_dir, 'load_audit.csv')
    
    with open(audit_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['table', 'rows_inserted', 'rejections'])
        writer.writeheader()
        writer.writerows(audit_records)
        
    print(f"Load complete. Audit report written to {audit_file}.")
    
    # Verify FK checks
    cursor.execute("PRAGMA foreign_key_check;")
    fk_errors = cursor.fetchall()
    if fk_errors:
        print(f"WARNING: {len(fk_errors)} Foreign Key constraint violations found!")
    else:
        print("Foreign Key checks passed successfully (0 errors).")
        
    conn.close()

if __name__ == '__main__':
    load_to_db()
