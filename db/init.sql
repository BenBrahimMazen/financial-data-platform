CREATE TABLE IF NOT EXISTS crypto_prices (
    id          SERIAL PRIMARY KEY,
    symbol      VARCHAR(20)    NOT NULL,
    price_usd   NUMERIC(18,6)  NOT NULL,
    market_cap  NUMERIC(24,2),
    volume_24h  NUMERIC(24,2),
    price_change_24h NUMERIC(10,4),
    fetched_at  TIMESTAMP      DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_symbol_time 
ON crypto_prices (symbol, fetched_at DESC);