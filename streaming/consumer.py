import json
import logging
import sys
import sqlite3
from kafka import KafkaConsumer
from dotenv import load_dotenv
import os

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
KAFKA_TOPIC  = os.getenv("KAFKA_TOPIC",  "crypto_prices")
DB_PATH      = "financial_data.db"

INSERT_SQL = """
    INSERT INTO crypto_prices
        (symbol, price_usd, market_cap, volume_24h, price_change_24h, fetched_at)
    VALUES
        (:symbol, :price_usd, :market_cap, :volume_24h, :price_change_24h, :fetched_at)
"""

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS crypto_prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        price_usd REAL NOT NULL,
        market_cap REAL,
        volume_24h REAL,
        price_change_24h REAL,
        fetched_at TEXT
    )""")
    conn.commit()
    return conn

def create_consumer():
    return KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_BROKER,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="latest",
        group_id="crypto-consumer-group"
    )

def run():
    log.info("Connecting to SQLite...")
    conn = get_db_connection()
    log.info("Connected to SQLite.")
    log.info("Connecting to Kafka...")
    consumer = create_consumer()
    log.info("Listening on topic " + KAFKA_TOPIC + "...")
    for message in consumer:
        record = message.value
        symbol = record["symbol"]
        price  = float(record["price_usd"])
        ts     = record["fetched_at"]
        try:
            conn.execute(INSERT_SQL, record)
            conn.commit()
            log.info("Stored -> " + symbol + " $" + str(round(price, 2)) + " at " + ts)
        except Exception as e:
            log.error("DB insert error: " + str(e))
            conn = get_db_connection()

if __name__ == "__main__":
    run()
