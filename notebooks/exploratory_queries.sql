-- Exploratory Queries for Nifty100 Database (Sprint 1 Wrap-up)

-- Query 1: Verify the number of companies loaded (Should be 92)
SELECT COUNT(*) AS company_count FROM companies;

-- Query 2: List the top 5 companies by Total Assets in 2024
SELECT c.company_name, b.total_assets 
FROM balancesheet b
JOIN companies c ON b.company_id = c.id
WHERE b.year = 2024
ORDER BY b.total_assets DESC
LIMIT 5;

-- Query 3: Find companies with highest compounded sales growth
SELECT c.company_name, a.compounded_sales_growth
FROM analysis a
JOIN companies c ON a.company_id = c.id
ORDER BY a.compounded_sales_growth DESC
LIMIT 5;

-- Query 4: Calculate average Operating Profit Margin (OPM) by Sector
SELECT s.broad_sector, AVG(p.opm_percentage) as avg_opm
FROM profitandloss p
JOIN sectors s ON p.company_id = s.company_id
WHERE p.year = 2024
GROUP BY s.broad_sector
ORDER BY avg_opm DESC;

-- Query 5: Find companies with more than 10 years of P&L data available
SELECT company_id, COUNT(year) as years_of_data
FROM profitandloss
GROUP BY company_id
HAVING years_of_data > 10;

-- Query 6: Latest stock prices (closing) for top 5 companies by index weight
SELECT s.company_id, sp.close_price, s.index_weight_pct
FROM stock_prices sp
JOIN sectors s ON sp.company_id = s.company_id
WHERE sp.date = (SELECT MAX(date) FROM stock_prices)
ORDER BY s.index_weight_pct DESC
LIMIT 5;

-- Query 7: Identify companies with negative Net Profit in the latest year (2024)
SELECT c.company_name, p.net_profit
FROM profitandloss p
JOIN companies c ON p.company_id = c.id
WHERE p.year = 2024 AND p.net_profit < 0;

-- Query 8: Compare Debt-to-Equity ratios across sub-sectors
SELECT s.sub_sector, AVG(fr.debt_to_equity) as avg_debt_to_equity
FROM financial_ratios fr
JOIN sectors s ON fr.company_id = s.company_id
WHERE fr.year = 2024 AND fr.debt_to_equity IS NOT NULL
GROUP BY s.sub_sector
ORDER BY avg_debt_to_equity DESC;

-- Query 9: List benchmark peer groups
SELECT peer_group_name, COUNT(company_id) as number_of_companies
FROM peer_groups
WHERE is_benchmark = 1
GROUP BY peer_group_name;

-- Query 10: Count the number of annual reports available per year
SELECT year, COUNT(Annual_Report) as reports_available
FROM documents
WHERE Annual_Report IS NOT NULL
GROUP BY year
ORDER BY year DESC;
