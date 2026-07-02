import pytest
from src.analytics.cashflow_kpis import (
    calculate_free_cash_flow,
    calculate_cfo_quality_score,
    get_cfo_quality_label,
    calculate_capex_intensity,
    get_capex_intensity_label,
    calculate_fcf_conversion_rate,
    get_capital_allocation_pattern
)

def test_free_cash_flow():
    assert calculate_free_cash_flow(100, -50) == 50

def test_cfo_quality_score():
    assert calculate_cfo_quality_score(150, 100) == 1.5

def test_cfo_quality_score_zero_pat():
    assert calculate_cfo_quality_score(100, 0) is None

def test_capex_intensity():
    assert calculate_capex_intensity(-50, 1000) == 5.0

def test_capex_intensity_zero_sales():
    assert calculate_capex_intensity(-50, 0) is None

def test_capital_allocation_pattern_reinvestor():
    assert get_capital_allocation_pattern(100, -50, -20, 0.8) == 'Reinvestor'

def test_capital_allocation_pattern_shareholder_returns():
    assert get_capital_allocation_pattern(100, -50, -20, 1.2) == 'Shareholder Returns'

def test_capital_allocation_pattern_cash_accumulator():
    assert get_capital_allocation_pattern(10, 10, 10, 1.0) == 'Cash Accumulator'
