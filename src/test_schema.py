import pandas as pd

from storage import write_parquet


df = pd.DataFrame({
    "customer_id": ["C001"],
    "asset_id": ["FRY001"],
    "sensor_id": ["S001"],
    "timestamp": [
        pd.Timestamp("2026-12-01", tz="UTC")
    ],
    "metric_value": ["ERROR"],
})

write_parquet(df, "telemetry")