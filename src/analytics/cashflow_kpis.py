def calculate_free_cash_flow(operating_activity, investing_activity):
    if operating_activity is None or investing_activity is None:
        return None
    return operating_activity + investing_activity

def calculate_cfo_quality_score(cfo, pat):
    """
    Computes a single year CFO/PAT ratio. (Averaging handled in engine).
    Returns ratio.
    """
    if cfo is None or pat is None or pat == 0:
        return None
    return cfo / pat

def get_cfo_quality_label(avg_cfo_quality):
    if avg_cfo_quality is None:
        return None
    if avg_cfo_quality > 1.0:
        return 'High Quality'
    elif avg_cfo_quality >= 0.5:
        return 'Moderate'
    else:
        return 'Accrual Risk'

def calculate_capex_intensity(investing_activity, sales):
    if investing_activity is None or sales is None or sales == 0:
        return None
    return (abs(investing_activity) / sales) * 100

def get_capex_intensity_label(capex_intensity):
    if capex_intensity is None:
        return None
    if capex_intensity < 3.0:
        return 'Asset Light'
    elif capex_intensity <= 8.0:
        return 'Moderate'
    else:
        return 'Capital Intensive'

def calculate_fcf_conversion_rate(fcf, operating_profit):
    if fcf is None or operating_profit is None or operating_profit == 0:
        return None
    return (fcf / operating_profit) * 100

def get_capital_allocation_pattern(cfo, cfi, cff, cfo_pat_ratio):
    if cfo is None or cfi is None or cff is None:
        return None
        
    cfo_sign = '+' if cfo >= 0 else '-'
    cfi_sign = '+' if cfi >= 0 else '-'
    cff_sign = '+' if cff >= 0 else '-'
    
    pattern = (cfo_sign, cfi_sign, cff_sign)
    
    if pattern == ('+', '-', '-'):
        if cfo_pat_ratio is not None and cfo_pat_ratio > 1.0:
            return 'Shareholder Returns'
        return 'Reinvestor'
    elif pattern == ('+', '+', '-'):
        return 'Liquidating Assets'
    elif pattern == ('-', '+', '+'):
        return 'Distress Signal'
    elif pattern == ('-', '-', '+'):
        return 'Growth Funded by Debt'
    elif pattern == ('+', '+', '+'):
        return 'Cash Accumulator'
    elif pattern == ('-', '-', '-'):
        return 'Pre-Revenue'
    elif pattern == ('+', '-', '+'):
        return 'Mixed'
        
    return 'Mixed'
