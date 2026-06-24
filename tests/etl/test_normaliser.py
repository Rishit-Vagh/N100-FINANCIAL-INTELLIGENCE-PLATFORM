import pytest
import pandas as pd
import numpy as np
from src.etl.normaliser import normalize_year, normalize_ticker

# 23 tests for normalize_year
@pytest.mark.parametrize("input_val, expected", [
    ('2023', 2023),
    ('Mar 2023', 2023),
    ('FY23', 2023),
    ('23', 2023),
    (2023, 2023),
    (2023.0, 2023),
    ('2023-03-31', 2023),
    ('31/03/2023', 2023),
    ('March 2022', 2022),
    ('1999', 1999),
    ('FY 21', 2021),
    (' FY20 ', 2020),
    ('19', 2019),
    (' 18 ', 2018),
    ('2024', 2024),
    ('Q1 2020', 2020),
    ('2021-22', 2021),
    ('FY21-22', 2022),
    ('99', 1999),
    (None, None),
    (np.nan, None),
    ('Unknown', None),
    ('', None)
])
def test_normalize_year(input_val, expected):
    assert normalize_year(input_val) == expected

# 16 tests for normalize_ticker
@pytest.mark.parametrize("input_val, expected", [
    ('RELIANCE.NS', 'RELIANCE'),
    ('TCS.BO', 'TCS'),
    ('INFY NS', 'INFY'),
    ('WIPRO BO', 'WIPRO'),
    ('HDFC', 'HDFC'),
    (' reliance.ns ', 'RELIANCE'),
    (' tcs.bo ', 'TCS'),
    ('infy', 'INFY'),
    ('ITC.NS', 'ITC'),
    ('HDFCBANK.BO', 'HDFCBANK'),
    ('SBIN NS', 'SBIN'),
    ('ICICIBANK BO', 'ICICIBANK'),
    ('KOTAKBANK', 'KOTAKBANK'),
    (None, None),
    (np.nan, None),
    ('', '')
])
def test_normalize_ticker(input_val, expected):
    assert normalize_ticker(input_val) == expected
