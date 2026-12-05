from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
BRONZE_DIR = DATA_DIR / "bronze"

CUSTOMERS = [
    {"customer_id": "C001", "customer_name": "Restaurant A"},
    {"customer_id": "C002", "customer_name": "Hotel B"},
]

READING_INTERVAL_MINUTES = 5
HISTORY_DAYS = 30
RANDOM_SEED = 42

ASSETS = {
    "FRY001": {
        "asset_type": "fryer",
        "sensors": [
            {
                "sensor_id": "S001",
                "sensor_name": "oil_tank_1_temp",
                "metric_name": "temperature",
                "unit": "C",
                "mean": 175,
                "std": 3,
            },
            {
                "sensor_id": "S002",
                "sensor_name": "oil_tank_2_temp",
                "metric_name": "temperature",
                "unit": "C",
                "mean": 175,
                "std": 3,
            },
            {
                "sensor_id": "S003",
                "sensor_name": "heater_current",
                "metric_name": "current",
                "unit": "A",
                "mean": 12,
                "std": 0.5,
            },
        ],
    },
    "OVN001": {
        "asset_type": "combi_oven",
        "sensors": [
            {
                "sensor_id": "S001",
                "sensor_name": "chamber_temp",
                "metric_name": "temperature",
                "unit": "C",
                "mean": 190,
                "std": 5,
            },
            {
                "sensor_id": "S002",
                "sensor_name": "heater_current",
                "metric_name": "current",
                "unit": "A",
                "mean": 15,
                "std": 0.8,
            },
        ],
    },
    "REF001": {
        "asset_type": "refrigeration",
        "sensors": [
            {
                "sensor_id": "S001",
                "sensor_name": "air_temp",
                "metric_name": "temperature",
                "unit": "C",
                "mean": 3,
                "std": 0.5,
            },
            {
                "sensor_id": "S002",
                "sensor_name": "compressor_current",
                "metric_name": "current",
                "unit": "A",
                "mean": 5,
                "std": 0.3,
            },
        ],
    },
}