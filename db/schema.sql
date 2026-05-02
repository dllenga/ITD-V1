CREATE TABLE IF NOT EXISTS watchlist_tickers (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(16) NOT NULL UNIQUE,
    company_name VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS signal_scans (
    id SERIAL PRIMARY KEY,
    watchlist_ticker_id INTEGER NOT NULL REFERENCES watchlist_tickers(id) ON DELETE CASCADE,
    ticker VARCHAR(16) NOT NULL,
    trading_date DATE NOT NULL,
    close_price DOUBLE PRECISION NOT NULL,
    previous_close DOUBLE PRECISION,
    price_change_pct DOUBLE PRECISION NOT NULL,
    price_move_z_score DOUBLE PRECISION NOT NULL,
    volume INTEGER NOT NULL,
    avg_volume_20d DOUBLE PRECISION NOT NULL,
    avg_volume_30d DOUBLE PRECISION NOT NULL,
    volume_multiple_30d DOUBLE PRECISION NOT NULL,
    volume_spike BOOLEAN NOT NULL DEFAULT FALSE,
    options_volume INTEGER,
    options_open_interest INTEGER,
    options_volume_multiple DOUBLE PRECISION,
    options_signal BOOLEAN NOT NULL DEFAULT FALSE,
    suspicion_score INTEGER NOT NULL CHECK (suspicion_score >= 0 AND suspicion_score <= 100),
    explanation TEXT NOT NULL,
    news JSONB NOT NULL DEFAULT '[]'::jsonb,
    filings JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_signal_scan_ticker_date UNIQUE (ticker, trading_date)
);

CREATE INDEX IF NOT EXISTS ix_watchlist_tickers_ticker ON watchlist_tickers(ticker);
CREATE INDEX IF NOT EXISTS ix_signal_scans_ticker ON signal_scans(ticker);
CREATE INDEX IF NOT EXISTS ix_signal_scans_trading_date ON signal_scans(trading_date);
