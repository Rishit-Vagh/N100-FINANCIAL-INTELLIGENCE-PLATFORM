def calculate_cagr(start_val, end_val, years_elapsed, target_years):
    """
    Computes Compound Annual Growth Rate and handles edge cases.
    Returns: (cagr_value, flag_label)
    """
    if start_val is None or end_val is None or years_elapsed is None:
        return None, 'INSUFFICIENT'
        
    if years_elapsed < target_years:
        return None, 'INSUFFICIENT'
        
    if start_val == 0:
        return None, 'ZERO_BASE'
        
    if start_val > 0 and end_val < 0:
        return None, 'DECLINE_TO_LOSS'
        
    if start_val < 0 and end_val > 0:
        return None, 'TURNAROUND'
        
    if start_val < 0 and end_val < 0:
        return None, 'BOTH_NEGATIVE'
        
    # Standard positive case (end_val can be 0)
    cagr = ((end_val / start_val) ** (1 / years_elapsed) - 1) * 100
    return cagr, None
