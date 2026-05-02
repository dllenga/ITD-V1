INSERT INTO watchlist_tickers (ticker, company_name) VALUES
    ('AAPL', 'Apple Inc.'),
    ('MSFT', 'Microsoft Corporation'),
    ('NVDA', 'NVIDIA Corporation'),
    ('TSLA', 'Tesla, Inc.'),
    ('AMZN', 'Amazon.com, Inc.')
ON CONFLICT (ticker) DO NOTHING;
