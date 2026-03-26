import sqlite3
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib
import os
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

DB_PATH    = "financial_data.db"
MODEL_DIR  = "ml/models"
os.makedirs(MODEL_DIR, exist_ok=True)


def load_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("""
        SELECT symbol, price_usd, market_cap, volume_24h, price_change_24h, fetched_at
        FROM crypto_prices
        ORDER BY fetched_at ASC
    """, conn)
    conn.close()
    log.info("Loaded " + str(len(df)) + " rows from SQLite")
    return df


def engineer_features(df):
    df = df.copy()
    df["fetched_at"] = pd.to_datetime(df["fetched_at"])
    df = df.sort_values(["symbol", "fetched_at"])

    for symbol in df["symbol"].unique():
        mask = df["symbol"] == symbol
        df.loc[mask, "price_pct_change"] = df.loc[mask, "price_usd"].pct_change()
        df.loc[mask, "price_rolling_mean"] = df.loc[mask, "price_usd"].rolling(3, min_periods=1).mean()
        df.loc[mask, "price_rolling_std"]  = df.loc[mask, "price_usd"].rolling(3, min_periods=1).std().fillna(0)
        df.loc[mask, "volume_rolling_mean"] = df.loc[mask, "volume_24h"].rolling(3, min_periods=1).mean()

    df = df.fillna(0)
    log.info("Features engineered successfully")
    return df


def train_model(df):
    features = [
        "price_usd",
        "price_pct_change",
        "price_rolling_mean",
        "price_rolling_std",
        "volume_24h",
        "volume_rolling_mean",
        "price_change_24h"
    ]

    X = df[features].values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = IsolationForest(
        n_estimators=100,
        contamination=0.05,
        random_state=42
    )
    model.fit(X_scaled)

    df["anomaly_score"] = model.decision_function(X_scaled)
    df["is_anomaly"]    = model.predict(X_scaled)
    df["is_anomaly"]    = df["is_anomaly"].map({1: 0, -1: 1})

    anomalies = df[df["is_anomaly"] == 1]
    log.info("Model trained. Anomalies found: " + str(len(anomalies)))
    log.info("Anomaly rate: " + str(round(len(anomalies)/len(df)*100, 2)) + "%")

    joblib.dump(model,  MODEL_DIR + "/isolation_forest.pkl")
    joblib.dump(scaler, MODEL_DIR + "/scaler.pkl")
    joblib.dump(features, MODEL_DIR + "/features.pkl")
    log.info("Model saved to " + MODEL_DIR)

    return model, scaler, features, df


def show_results(df):
    print("\n=== Sample predictions ===")
    sample = df[["symbol", "price_usd", "anomaly_score", "is_anomaly"]].tail(9)
    print(sample.to_string(index=False))

    anomalies = df[df["is_anomaly"] == 1]
    if len(anomalies) > 0:
        print("\n=== Detected anomalies ===")
        print(anomalies[["symbol", "price_usd", "fetched_at", "anomaly_score"]].to_string(index=False))
    else:
        print("\nNo anomalies detected yet - need more data variance")


if __name__ == "__main__":
    df = load_data()
    df = engineer_features(df)
    model, scaler, features, df = train_model(df)
    show_results(df)
