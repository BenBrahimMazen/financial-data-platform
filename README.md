# Real-Time Crypto Financial Platform

A end-to-end data engineering and ML platform that streams live cryptocurrency
data, detects anomalies using machine learning, and serves predictions via a
REST API and interactive dashboard.

---

## Architecture
```
CoinGecko API
      ↓
Kafka Producer (ingestion/producer.py)
      ↓
Kafka Topic: crypto_prices
      ↓
Kafka Consumer (streaming/consumer.py)
      ↓
SQLite Database (financial_data.db)
      ↓
ML Model — Isolation Forest (ml/train.py)
      ↓
FastAPI (api/main.py) → Streamlit Dashboard (dashboard/app.py)
```

---

## Screenshots

### Dashboard — Live Prices & ML Predictions
![Dashboard](docs/screenshots/dashboard.png)

### Real-Time Price History
![Price History](docs/screenshots/price-history.png)

### Detected Anomalies
![Anomalies](docs/screenshots/anomalies.png)

### Price Statistics
![Stats](docs/screenshots/stats.png)

### API Documentation
![API Docs](docs/screenshots/api-docs.png)

## Tech Stack

| Layer | Technology |
|---|---|
| Data ingestion | CoinGecko REST API |
| Streaming | Apache Kafka + Zookeeper (Docker) |
| Storage | SQLite |
| ML | Scikit-learn — Isolation Forest |
| Feature engineering | Pandas, NumPy |
| API | FastAPI + Uvicorn |
| Dashboard | Streamlit + Plotly |
| Infrastructure | Docker, Docker Compose |
| Language | Python 3.13 |

---

## Features

- Live price streaming for BTC, ETH, and BNB every 15 seconds
- Real-time anomaly detection using Isolation Forest
- Feature engineering: rolling mean, rolling std, pct change, volume trends
- REST API with auto-generated Swagger documentation
- Interactive dashboard with live charts and ML prediction scores
- Fully containerized infrastructure with Docker Compose

---

## Project Structure
```
financial-data-platform/
├── docker-compose.yml        # Kafka + Zookeeper + PostgreSQL services
├── .env                      # Environment variables
├── requirements.txt          # Python dependencies
├── financial_data.db         # SQLite database (auto-created)
├── ingestion/
│   └── producer.py           # Fetches crypto prices → Kafka
├── streaming/
│   └── consumer.py           # Kafka → SQLite storage
├── db/
│   └── init.sql              # DB schema reference
├── ml/
│   ├── train.py              # Feature engineering + model training
│   └── models/               # Saved model artifacts
│       ├── isolation_forest.pkl
│       ├── scaler.pkl
│       └── features.pkl
├── api/
│   └── main.py               # FastAPI endpoints
└── dashboard/
    └── app.py                # Streamlit dashboard
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Health check |
| GET | `/latest` | Latest price for each coin |
| GET | `/history/{symbol}` | Price history for a coin |
| GET | `/predictions` | ML anomaly scores per coin |
| GET | `/anomalies` | All detected anomalies |
| GET | `/stats` | Min, max, avg price per coin |

Full interactive docs available at `http://localhost:8000/docs`

---

## ML Model

**Algorithm:** Isolation Forest  
**Why:** Unsupervised anomaly detection — no labeled data required.
Isolation Forest isolates anomalies by randomly partitioning data.
Anomalous points require fewer splits to isolate, resulting in lower
anomaly scores.

**Features used:**
- `price_usd` — raw price
- `price_pct_change` — percentage change between readings
- `price_rolling_mean` — 3-period rolling average
- `price_rolling_std` — 3-period rolling standard deviation
- `volume_24h` — trading volume
- `volume_rolling_mean` — 3-period volume rolling average
- `price_change_24h` — 24-hour price change

**Contamination:** 5% (expected anomaly rate)

---

## How to Run

### Prerequisites
- Docker Desktop
- Python 3.13
- Git

### 1. Clone the repository
```bash
git clone https://github.com/benbrahimmazen/financial-data-platform.git
cd financial-data-platform
```

### 2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Start infrastructure
```bash
docker-compose up -d
```

### 5. Start the producer (terminal 1)
```bash
python ingestion/producer.py
```

### 6. Start the consumer (terminal 2)
```bash
python streaming/consumer.py
```

### 7. Train the ML model (terminal 3)
```bash
python ml/train.py
```

### 8. Start the API (terminal 3)
```bash
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### 9. Start the dashboard (terminal 4)
```bash
python -m streamlit run dashboard/app.py
```

### 10. Open in browser
- Dashboard: `http://localhost:8501`
- API docs: `http://localhost:8000/docs`

---

## Design Decisions

**Why Kafka over simple polling?**
Kafka decouples the producer from the consumer. If the consumer goes down,
messages are retained in the topic and processed when it restarts. This
is how production data pipelines handle fault tolerance.

**Why Isolation Forest for anomaly detection?**
Financial data has no labeled anomalies to train a supervised model.
Isolation Forest works unsupervised — it learns what "normal" looks like
and flags deviations automatically.

**Why SQLite instead of PostgreSQL?**
SQLite requires zero infrastructure and works identically to PostgreSQL
for read-heavy analytical workloads at this scale. The schema is identical
to the PostgreSQL init.sql — swapping the driver is a one-line change
for production deployment.

**Why FastAPI?**
FastAPI generates OpenAPI documentation automatically, has built-in
data validation via Pydantic, and is async-ready for high-throughput
serving. It is the industry standard for ML model serving in Python.

---

