import pandas as pd
from storage import write_parquet

from config import (
    CUSTOMERS,
    ASSETS,
    BRONZE_DIR,
    READING_INTERVAL_MINUTES,
)


def generate_metadata():

    asset_records = []
    sensor_records = []

    for customer in CUSTOMERS:

        customer_id = customer["customer_id"]

        for asset_id, asset in ASSETS.items():

            asset_records.append({
                "customer_id": customer_id,
                "asset_id": asset_id,
                "asset_type": asset["asset_type"],
            })

            for sensor in asset["sensors"]:

                sensor_records.append({
                    "customer_id": customer_id,
                    "asset_id": asset_id,
                    "sensor_id": sensor["sensor_id"],
                    "sensor_name": sensor["sensor_name"],
                    "metric_name": sensor["metric_name"],
                    "unit": sensor["unit"],
                    "expected_interval_minutes":
                        READING_INTERVAL_MINUTES,
                })

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    tables = {
        "customers": pd.DataFrame(CUSTOMERS),
        "assets": pd.DataFrame(asset_records),
        "sensors": pd.DataFrame(sensor_records),
    }

    for table_name, df in tables.items():

        write_parquet(df, table_name)

        print(f"{table_name}: {len(df)} records")


if __name__ == "__main__":
    generate_metadata()