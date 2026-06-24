import re
import pandas as pd

def normalize_year(year_val):
    """
    Normalizes different year formats into a standard integer year.
    Examples: 'Mar 2023' -> 2023, 'FY23' -> 2023, '23' -> 2023, 2023 -> 2023
    """
    if pd.isna(year_val):
        return None
    
    # If it's already an int or float, convert directly
    if isinstance(year_val, (int, float)):
        try:
            return int(year_val)
        except ValueError:
            pass

    year_str = str(year_val).strip()
    
    # Check for explicit YYYY
    match = re.search(r'\b(19|20)\d{2}\b', year_str)
    if match:
        return int(match.group(0))
        
    # Check for YY, FYYY, FY YY
    match = re.search(r'(?:FY|-)?\s*(\d{2})$', year_str, re.IGNORECASE)
    if match:
        yy = int(match.group(1))
        # Assuming years are 1950-2049
        if yy >= 50:
            return 1900 + yy
        else:
            return 2000 + yy
            
    return None

def normalize_ticker(ticker_val):
    """
    Normalizes ticker symbols by removing suffixes and whitespace.
    Examples: 'RELIANCE.NS' -> 'RELIANCE', 'TCS BO' -> 'TCS'
    """
    if pd.isna(ticker_val):
        return None
    
    ticker_str = str(ticker_val).strip().upper()
    
    # Remove common suffixes like .NS, .BO, NS, BO
    ticker_str = re.sub(r'\.NS$', '', ticker_str)
    ticker_str = re.sub(r'\.BO$', '', ticker_str)
    ticker_str = re.sub(r'\s+BO$', '', ticker_str)
    ticker_str = re.sub(r'\s+NS$', '', ticker_str)
    
    return ticker_str.strip()
