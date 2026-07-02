import pytest
from src.analytics.cagr import calculate_cagr

def test_cagr_normal():
    val, flag = calculate_cagr(100, 161.051, 5, 5)
    assert flag is None
    assert round(val, 2) == 10.0

def test_cagr_insufficient_years():
    val, flag = calculate_cagr(100, 150, 3, 5)
    assert val is None
    assert flag == 'INSUFFICIENT'

def test_cagr_insufficient_none_inputs():
    val, flag = calculate_cagr(None, 150, 5, 5)
    assert val is None
    assert flag == 'INSUFFICIENT'

def test_cagr_zero_base():
    val, flag = calculate_cagr(0, 150, 5, 5)
    assert val is None
    assert flag == 'ZERO_BASE'

def test_cagr_decline_to_loss():
    val, flag = calculate_cagr(100, -50, 5, 5)
    assert val is None
    assert flag == 'DECLINE_TO_LOSS'

def test_cagr_turnaround():
    val, flag = calculate_cagr(-50, 100, 5, 5)
    assert val is None
    assert flag == 'TURNAROUND'

def test_cagr_both_negative():
    val, flag = calculate_cagr(-100, -50, 5, 5)
    assert val is None
    assert flag == 'BOTH_NEGATIVE'

def test_cagr_end_zero():
    val, flag = calculate_cagr(100, 0, 5, 5)
    assert flag is None
    assert val == -100.0

def test_cagr_decimal_years():
    val, flag = calculate_cagr(100, 133.1, 3.0, 3)
    assert flag is None
    assert round(val, 1) == 10.0

def test_cagr_same_value():
    val, flag = calculate_cagr(100, 100, 5, 5)
    assert flag is None
    assert val == 0.0
