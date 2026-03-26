# Real-Time Crypto Financial Platform

An end-to-end data engineering and ML platform that streams live cryptocurrency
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
![Dashboard](docs/screenshots/dashboard.PNG)

### Real-Time Price History
![Price History](docs/screenshots/price-history.PNG)

### Detected Anomalies
![Anomalies](docs/screenshots/anomalies.PNG)

### Price Statistics
![Stats](docs/screenshots/stats.PNG)

### API Documentation
![API Docs](docs/screenshots/api-docs.PNG)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Data ingestion | CoinGecko REST API (free, no key required) |
| Streaming | Apache Kafka + Zookeeper (Docker) |
| Storage | SQLite (zero-config, file-based) |
| ML | Scikit-learn — Isolation Forest |
| Feature engineering | Pandas, NumPy |
| API | FastAPI + Uvicorn |
| Dashboard | Streamlit + Plotly |
| Infrastructure | Docker, Docker Compose |
| Language | Python 3.13 |

---

## Features

- Streams live BTC, ETH and BNB prices every 15 seconds from CoinGecko
- Kafka decouples ingestion from storage — fault tolerant by design
- Feature engineering: rolling mean, rolling std, pct change, volume trends
- Unsupervised anomaly detection with Isolation Forest (no labels needed)
- REST API with 6 endpoints and auto-generated Swagger documentation
- Interactive dashboard with live price charts and ML prediction scores

---

## Project Structure
```
financial-data-platform/
├── docker-compose.yml        # Kafka + Zookeeper + PostgreSQL services
├── .env                      # Environment variables (not committed)
├── requirements.txt          # Python dependencies
├── docs/
│   └── screenshots/          # Dashboard and API screenshots
├── ingestion/
│   └── producer.py           # Fetches crypto prices → Kafka topic
├── streaming/
│   └── consumer.py           # Kafka → SQLite storage
├── db/
│   └── init.sql              # DB schema reference
├── ml/
│   ├── train.py              # Feature engineering + model training
│   └── models/               # Saved model artifacts (auto-generated)
├── api/
│   └── main.py               # FastAPI — 6 REST endpoints
└── dashboard/
    └── app.py                # Streamlit dashboard
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Health check |
| GET | `/latest` | Latest price for each coin |
| GET | `/history/{symbol}` | Price history for a coin (BTC, ETH, BNB) |
| GET | `/predictions` | ML anomaly scores per coin |
| GET | `/anomalies` | All detected anomalies with timestamps |
| GET | `/stats` | Min, max, avg price per coin |

Full interactive docs at `http://localhost:8000/docs`

---

## ML Model

**Algorithm:** Isolation Forest
**Why:** Financial price data has no pre-labeled anomalies, so supervised
learning is not possible here. Isolation Forest works unsupervised — it
learns what normal price behavior looks like and flags statistical outliers
automatically. Anomalous points are isolated in fewer random splits, which
gives them lower anomaly scores.

**Features used:**
- `price_usd` — raw price in USD
- `price_pct_change` — percentage change between readings
- `price_rolling_mean` — 3-period rolling average
- `price_rolling_std` — 3-period rolling standard deviation
- `volume_24h` — 24h trading volume
- `volume_rolling_mean` — 3-period volume rolling average
- `price_change_24h` — 24-hour price change from CoinGecko

**Contamination rate:** 5%

---

## How to Run

### Prerequisites
- Docker Desktop (running)
- Python 3.13
- Git

### 1. Clone the repository
```bash
git clone https://github.com/BenBrahimMazen/financial-data-platform.git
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

### 5. Start the producer — terminal 1
```bash
python ingestion/producer.py
```

### 6. Start the consumer — terminal 2
```bash
python streaming/consumer.py
```

### 7. Train the ML model — terminal 3
```bash
python ml/train.py
```

### 8. Start the API — terminal 3
```bash
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### 9. Start the dashboard — terminal 4
```bash
python -m streamlit run dashboard/app.py
```

### 10. Open in browser
- Dashboard → `http://localhost:8501`
- API docs → `http://localhost:8000/docs`

---

## Design Decisions

**Why Kafka over simple polling?**
Kafka decouples the producer from the consumer. If the consumer crashes,
messages are retained in the topic and processed when it restarts — this
is how production pipelines handle fault tolerance. A simple polling loop
would lose data during downtime.

**Why Isolation Forest for anomaly detection?**
Real financial data has no labeled anomalies to train a supervised model.
Isolation Forest learns the normal distribution of prices and volumes, then
flags anything statistically unusual — no ground truth labels required.

**Why SQLite instead of PostgreSQL?**
SQLite requires zero infrastructure and handles this analytical workload
perfectly. The schema is identical to the PostgreSQL `init.sql` included
in the repo — swapping drivers for production is a single line change.

**Why FastAPI?**
Auto-generated OpenAPI docs, built-in Pydantic validation, and
async support make it the standard for ML model serving in Python.
The `/docs` endpoint gives any developer an instant interactive API explorer.

---

