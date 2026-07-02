import pytest
from src.analytics.ratios import (
    calculate_net_profit_margin,
    calculate_operating_profit_margin,
    calculate_return_on_equity,
    calculate_return_on_capital_employed,
    calculate_return_on_assets,
    calculate_debt_to_equity,
    calculate_interest_coverage,
    calculate_net_debt,
    calculate_asset_turnover
)

# Day 08 Tests (8 tests)
def test_npm_normal():
    assert calculate_net_profit_margin(100, 1000) == 10.0

def test_npm_zero_sales():
    assert calculate_net_profit_margin(100, 0) is None

def test_opm_normal():
    assert calculate_operating_profit_margin(150, 1000) == 15.0

def test_roe_normal():
    assert calculate_return_on_equity(100, 500, 500) == 10.0

def test_roe_negative_equity():
    assert calculate_return_on_equity(100, -100, -100) is None

def test_roe_zero_equity():
    assert calculate_return_on_equity(100, 0, 0) is None

def test_roce_normal():
    assert calculate_return_on_capital_employed(150, 500, 400, 100) == 15.0

def test_roa_zero_assets():
    assert calculate_return_on_assets(100, 0) is None

# Day 09 Tests (8 tests)
def test_de_normal():
    assert calculate_debt_to_equity(500, 500, 500) == 0.5

def test_de_debt_free():
    assert calculate_debt_to_equity(0, 1000, 0) == 0.0

def test_de_negative_equity():
    assert calculate_debt_to_equity(500, -100, -100) is None

def test_icr_normal():
    assert calculate_interest_coverage(100, 50, 50) == 3.0

def test_icr_zero_interest():
    assert calculate_interest_coverage(100, 50, 0) is None

def test_net_debt_normal():
    assert calculate_net_debt(500, 200) == 300

def test_asset_turnover_normal():
    assert calculate_asset_turnover(1000, 500) == 2.0

def test_asset_turnover_zero():
    assert calculate_asset_turnover(1000, 0) is None
