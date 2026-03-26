import sqlite3
import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI(title="Financial Data Platform API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH   = "financial_data.db"
MODEL_DIR = "ml/models"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def load_models():
    model    = joblib.load(MODEL_DIR + "/isolation_forest.pkl")
    scaler   = joblib.load(MODEL_DIR + "/scaler.pkl")
    features = joblib.load(MODEL_DIR + "/features.pkl")
    return model, scaler, features


def compute_predictions(df):
    for symbol in df["symbol"].unique():
        mask = df["symbol"] == symbol
        df.loc[mask, "price_pct_change"]    = df.loc[mask, "price_usd"].pct_change()
        df.loc[mask, "price_rolling_mean"]  = df.loc[mask, "price_usd"].rolling(3, min_periods=1).mean()
        df.loc[mask, "price_rolling_std"]   = df.loc[mask, "price_usd"].rolling(3, min_periods=1).std().fillna(0)
        df.loc[mask, "volume_rolling_mean"] = df.loc[mask, "volume_24h"].rolling(3, min_periods=1).mean()
    df = df.fillna(0)
    model, scaler, features = load_models()
    X = df[features].values
    X_scaled = scaler.transform(X)
    df["anomaly_score"] = model.decision_function(X_scaled)
    df["is_anomaly"]    = model.predict(X_scaled)
    df["is_anomaly"]    = df["is_anomaly"].map({1: 0, -1: 1})
    return df


@app.get("/")
def root():
    return {"status": "ok", "message": "Financial Data Platform API"}


@app.get("/latest")
def get_latest():
    conn = get_db()
    rows = conn.execute("""
        SELECT symbol, price_usd, market_cap, volume_24h, price_change_24h, fetched_at
        FROM crypto_prices
        GROUP BY symbol
        HAVING fetched_at = MAX(fetched_at)
        ORDER BY symbol
    """).fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.get("/history/{symbol}")
def get_history(symbol: str, limit: int = 50):
    conn = get_db()
    rows = conn.execute("""
        SELECT symbol, price_usd, market_cap, volume_24h, price_change_24h, fetched_at
        FROM crypto_prices
        WHERE symbol = ?
        ORDER BY fetched_at DESC
        LIMIT ?
    """, (symbol.upper(), limit)).fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.get("/predictions")
def get_predictions():
    conn = get_db()
    df = pd.read_sql_query(
        "SELECT symbol, price_usd, market_cap, volume_24h, price_change_24h, fetched_at FROM crypto_prices ORDER BY fetched_at ASC",
        conn
    )
    conn.close()
    if len(df) == 0:
        return {"error": "No data available"}
    df = compute_predictions(df)
    latest = df.groupby("symbol").last().reset_index()
    result = []
    for _, row in latest.iterrows():
        result.append({
            "symbol":        row["symbol"],
            "price_usd":     row["price_usd"],
            "anomaly_score": round(float(row["anomaly_score"]), 4),
            "is_anomaly":    int(row["is_anomaly"]),
            "fetched_at":    str(row["fetched_at"])
        })
    return result


@app.get("/anomalies")
def get_anomalies():
    conn = get_db()
    df = pd.read_sql_query(
        "SELECT symbol, price_usd, market_cap, volume_24h, price_change_24h, fetched_at FROM crypto_prices ORDER BY fetched_at ASC",
        conn
    )
    conn.close()
    if len(df) == 0:
        return []
    df = compute_predictions(df)
    anomalies = df[df["is_anomaly"] == 1][["symbol", "price_usd", "anomaly_score", "fetched_at"]]
    return anomalies.to_dict(orient="records")


@app.get("/stats")
def get_stats():
    conn = get_db()
    rows = conn.execute("""
        SELECT symbol,
               COUNT(*)        as total_records,
               MIN(price_usd)  as min_price,
               MAX(price_usd)  as max_price,
               AVG(price_usd)  as avg_price
        FROM crypto_prices
        GROUP BY symbol
    """).fetchall()
    conn.close()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
