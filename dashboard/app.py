import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Crypto Financial Platform",
    layout="wide"
)

st.title("Real-Time Crypto Financial Platform")
st.caption("Live data powered by CoinGecko | ML anomaly detection via Isolation Forest")

def fetch(endpoint):
    try:
        r = requests.get(API_URL + endpoint, timeout=5)
        return r.json()
    except:
        return None

col1, col2, col3 = st.columns(3)
latest = fetch("/latest")
if latest:
    for i, coin in enumerate(latest):
        col = [col1, col2, col3][i % 3]
        change = coin.get("price_change_24h", 0) or 0
        arrow = "up" if change >= 0 else "down"
        with col:
            st.metric(
                label=coin["symbol"],
                value=f"${coin['price_usd']:,.2f}",
                delta=f"{abs(change):.2f}% (24h)"
            )

st.divider()

col_left, col_right = st.columns([2, 1])

with col_left:
    st.subheader("Price History")
    symbol = st.selectbox("Select coin", ["BTC", "ETH", "BNB"])
    history = fetch("/history/" + symbol + "?limit=100")
    if history:
        df = pd.DataFrame(history)
        df["fetched_at"] = pd.to_datetime(df["fetched_at"])
        df = df.sort_values("fetched_at")
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df["fetched_at"],
            y=df["price_usd"],
            mode="lines+markers",
            name=symbol,
            line=dict(color="#00d4ff", width=2),
            marker=dict(size=4)
        ))
        fig.update_layout(
            template="plotly_dark",
            height=350,
            margin=dict(l=0, r=0, t=0, b=0),
            xaxis_title="Time",
            yaxis_title="Price (USD)"
        )
        st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("ML Predictions")
    predictions = fetch("/predictions")
    if predictions:
        for p in predictions:
            is_anomaly = p.get("is_anomaly", 0)
            score = p.get("anomaly_score", 0)
            status = "ANOMALY DETECTED" if is_anomaly else "Normal"
            st.markdown(f"**{p['symbol']}** — {status}")
            st.progress(min(abs(score), 1.0), text=f"Score: {score:.4f}")
            st.caption(f"Price: ${p['price_usd']:,.2f}")
            st.divider()

st.subheader("Detected Anomalies")
anomalies = fetch("/anomalies")
if anomalies and len(anomalies) > 0:
    df_anom = pd.DataFrame(anomalies)
    st.dataframe(df_anom, use_container_width=True)
else:
    st.info("No anomalies detected yet - system is stable.")

st.subheader("Price Statistics")
stats = fetch("/stats")
if stats:
    df_stats = pd.DataFrame(stats)
    df_stats["avg_price"] = df_stats["avg_price"].round(2)
    df_stats["min_price"] = df_stats["min_price"].round(2)
    df_stats["max_price"] = df_stats["max_price"].round(2)
    fig2 = px.bar(
        df_stats,
        x="symbol",
        y="avg_price",
        color="symbol",
        title="Average Price by Coin",
        template="plotly_dark",
        color_discrete_sequence=["#00d4ff", "#ff6b6b", "#ffd93d"]
    )
    fig2.update_layout(height=300, margin=dict(l=0, r=0, t=40, b=0))
    st.plotly_chart(fig2, use_container_width=True)

st.divider()
if st.button("Refresh Data"):
    st.rerun()