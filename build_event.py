from pathlib import Path

import pandas as pd


KEYS = ["customer_id", "asset_id", "sensor_id"]

SILVER_DIR = Path("data/silver")
GOLD_DIR = Path("data/gold")


def merge_windows(df, interval):
    """
    Merge overlapping or consecutive detection windows
    for the same sensor.
    """

    merged = []

    df = df.sort_values(KEYS + ["start_time"])

    for row in df.to_dict("records"):

        if merged:

            previous = merged[-1]

            same_sensor = all(
                previous[key] == row[key]
                for key in KEYS
            )

            overlapping = (
                row["start_time"] <= previous["end_time"]
            )

            same_flatline_value = (
                row["event_type"] != "FLATLINE"
                or row["evidence_value"]
                == previous["evidence_value"]
            )

            if same_sensor and overlapping and same_flatline_value:

                previous["end_time"] = max(
                    previous["end_time"],
                    row["end_time"],
                )

                previous["evidence_value"] = max(
                    previous["evidence_value"],
                    row["evidence_value"],
                )

                continue

        merged.append(row)

    return merged


def build_event_register():

    gaps = pd.read_parquet(
        SILVER_DIR / "gaps.parquet"
    )

    flatlines = pd.read_parquet(
        SILVER_DIR / "flatlines.parquet"
    )

    drift = pd.read_parquet(
        GOLD_DIR / "drift_scores.parquet"
    )

    events = []

    # 1. Missing reading events

    for row in gaps.itertuples(index=False):

        events.append({
            "customer_id": row.customer_id,
            "asset_id": row.asset_id,
            "sensor_id": row.sensor_id,
            "event_type": "GAP",
            "category": "SENSOR_HEALTH",
            "start_time": (
                row.previous_timestamp
                + pd.Timedelta(
                    minutes=row.expected_interval_minutes
                )
            ),
            "end_time": row.next_timestamp,
            "detected_at": row.next_timestamp,
            "evidence_value": row.missing_readings,
            "evidence_metric": "missing_readings",
        })

    # 2. Flatline events

    flat = flatlines[KEYS].copy()

    flat["event_type"] = "FLATLINE"
    flat["category"] = "SENSOR_HEALTH"

    flat["start_time"] = flatlines["window_start"]

    flat["end_time"] = (
        flatlines["window_end"]
        + pd.Timedelta(minutes=5)
    )

    flat["detected_at"] = flatlines["window_end"]
    flat["evidence_value"] = flatlines["metric_value"]
    flat["evidence_metric"] = "stuck_temperature_c"

    events.extend(
        merge_windows(flat, interval="5min")
    )

    # 3. Equipment drift events

    warnings = drift[
        drift["status"] == "WARNING"
    ].copy()

    warnings = warnings.reset_index(drop=True)

    drift_events = warnings[KEYS].copy()

    drift_events["event_type"] = "DRIFT"
    drift_events["category"] = "EQUIPMENT_HEALTH"

    drift_events["start_time"] = pd.to_datetime(
        warnings["reading_date"], utc=True
    )

    drift_events["end_time"] = (
        drift_events["start_time"]
        + pd.Timedelta(days=1)
    )

    drift_events["detected_at"] = drift_events["end_time"]

    drift_events["evidence_value"] = (
        warnings["deviation_pct"]
    )

    drift_events["evidence_metric"] = "peak_deviation_pct"

    events.extend(
        merge_windows(drift_events, interval="1day")
    )

    columns = KEYS + [
        "event_type",
        "category",
        "start_time",
        "end_time",
        "detected_at",
        "evidence_value",
        "evidence_metric",
    ]

    result = pd.DataFrame(events, columns=columns)

    for column in ["start_time", "end_time", "detected_at"]:
        result[column] = pd.to_datetime(
            result[column], utc=True
        )

    # Generate a reproducible event identifier

    result["event_id"] = (
        result["customer_id"].astype(str)
        + "_"
        + result["asset_id"].astype(str)
        + "_"
        + result["sensor_id"].astype(str)
        + "_"
        + result["event_type"].astype(str)
        + "_"
        + result["start_time"].dt.strftime("%Y%m%d%H%M%S")
    )

    result = result.sort_values("start_time")

    GOLD_DIR.mkdir(parents=True, exist_ok=True)

    result.to_parquet(
        GOLD_DIR / "anomaly_events.parquet",
        index=False,
    )

    print(result.to_string(index=False))

    print(f"\nTotal events: {len(result)}")

    return result


if __name__ == "__main__":
    build_event_register()