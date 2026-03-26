import json
import time
import logging
import requests
from kafka import KafkaProducer
from dotenv import load_dotenv
import os

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
KAFKA_TOPIC  = os.getenv("KAFKA_TOPIC",  "crypto_prices")
API_URL      = os.getenv("COINGECKO_API_URL", "https://api.coingecko.com/api/v3")
FETCH_INTERVAL = 15  # seconds


def create_producer():
    return KafkaProducer(
        bootstrap_servers=KAFKA_BROKER,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        retries=5
    )


def fetch_prices():
    url = f"{API_URL}/simple/price"
    params = {
        "ids": "bitcoin,ethereum,binancecoin",
        "vs_currencies": "usd",
        "include_market_cap": "true",
        "include_24hr_vol": "true",
        "include_24hr_change": "true"
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def parse_prices(raw: dict) -> list:
    mapping = {
        "bitcoin":     "BTC",
        "ethereum":    "ETH",
        "binancecoin": "BNB"
    }
    records = []
    for coin_id, symbol in mapping.items():
        data = raw.get(coin_id, {})
        records.append({
            "symbol":           symbol,
            "price_usd":        data.get("usd"),
            "market_cap":       data.get("usd_market_cap"),
            "volume_24h":       data.get("usd_24h_vol"),
            "price_change_24h": data.get("usd_24h_change"),
            "fetched_at":       time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        })
    return records


def run():
    log.info("Starting producer — connecting to Kafka...")
    producer = create_producer()
    log.info(f"Connected. Publishing to topic '{KAFKA_TOPIC}' every {FETCH_INTERVAL}s")

    while True:
        try:
            raw    = fetch_prices()
            prices = parse_prices(raw)

            for record in prices:
                producer.send(KAFKA_TOPIC, value=record)
                log.info(f"Sent → {record['symbol']} ${record['price_usd']:,.2f}")

            producer.flush()

        except requests.RequestException as e:
            log.error(f"API error: {e}")
        except Exception as e:
            log.error(f"Unexpected error: {e}")

        time.sleep(FETCH_INTERVAL)


if __name__ == "__main__":
    run()