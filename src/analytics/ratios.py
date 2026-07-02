def calculate_net_profit_margin(net_profit, sales):
    if sales is None or net_profit is None or sales == 0:
        return None
    return (net_profit / sales) * 100

def calculate_operating_profit_margin(operating_profit, sales):
    if sales is None or operating_profit is None or sales == 0:
        return None
    return (operating_profit / sales) * 100

def calculate_return_on_equity(net_profit, equity_capital, reserves):
    if net_profit is None or equity_capital is None or reserves is None:
        return None
    equity = equity_capital + reserves
    if equity <= 0:
        return None
    return (net_profit / equity) * 100

def calculate_return_on_capital_employed(ebit, equity_capital, reserves, borrowings):
    if ebit is None or equity_capital is None or reserves is None or borrowings is None:
        return None
    capital_employed = equity_capital + reserves + borrowings
    if capital_employed <= 0:
        return None
    return (ebit / capital_employed) * 100

def calculate_return_on_assets(net_profit, total_assets):
    if net_profit is None or total_assets is None or total_assets == 0:
        return None
    return (net_profit / total_assets) * 100

# Leverage & Efficiency Ratios (Day 09)
def calculate_debt_to_equity(borrowings, equity_capital, reserves):
    if borrowings is None or equity_capital is None or reserves is None:
        return None
    if borrowings == 0:
        return 0.0
    equity = equity_capital + reserves
    if equity <= 0:
        return None
    return borrowings / equity

def calculate_interest_coverage(operating_profit, other_income, interest):
    if operating_profit is None or other_income is None or interest is None:
        return None
    if interest == 0:
        return None
    return (operating_profit + other_income) / interest

def calculate_net_debt(borrowings, investments):
    if borrowings is None or investments is None:
        return None
    return borrowings - investments

def calculate_asset_turnover(sales, total_assets):
    if sales is None or total_assets is None or total_assets == 0:
        return None
    return sales / total_assets
