import numpy as np
import pandas as pd


def inject_faults(df):

    df = df.copy()

    # 1. Sensor flatline
    flatline_mask = (
        (df["customer_id"] == "C001")
        & (df["asset_id"] == "FRY001")
        & (df["sensor_id"] == "S002")
        & (df["timestamp"] >= pd.Timestamp(
            "2026-11-25 11:00", tz="UTC"
        ))
        & (df["timestamp"] < pd.Timestamp(
            "2026-11-25 13:00", tz="UTC"
        ))
    )

    df.loc[flatline_mask, "metric_value"] = 175.0

    # 2. Missing readings
    gap_mask = (
        (df["customer_id"] == "C001")
        & (df["asset_id"] == "OVN001")
        & (df["sensor_id"] == "S001")
        & (df["timestamp"] >= pd.Timestamp(
            "2026-11-26 12:00", tz="UTC"
        ))
        & (df["timestamp"] < pd.Timestamp(
            "2026-11-26 13:00", tz="UTC"
        ))
    )

    df = df.loc[~gap_mask].copy()

    # 3. Gradual compressor current drift
    drift_start = pd.Timestamp(
        "2026-11-27", tz="UTC"
    )

    drift_mask = (
        (df["customer_id"] == "C001")
        & (df["asset_id"] == "REF001")
        & (df["sensor_id"] == "S002")
        & (df["timestamp"] >= drift_start)
        & (df["metric_value"] > 0)
    )

    elapsed_days = (
        df.loc[drift_mask, "timestamp"] - drift_start
    ).dt.total_seconds() / 86400

    drift = np.minimum(elapsed_days / 7, 1) * 2.5

    df.loc[drift_mask, "metric_value"] += drift

    df["metric_value"] = df["metric_value"].round(2)

    return df