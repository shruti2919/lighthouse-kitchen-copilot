import numpy as np
import pandas as pd

from storage import write_parquet
from inject_fault import inject_faults

from config import (
    ASSETS,
    BRONZE_DIR,
    READING_INTERVAL_MINUTES,
    HISTORY_DAYS,
    RANDOM_SEED,
)


def generate_telemetry():

    rng = np.random.default_rng(RANDOM_SEED)

    sensors = pd.read_parquet(
        BRONZE_DIR / "sensors.parquet"
    )

    timestamps = pd.date_range(
        start="2026-11-04",
        periods=(
            HISTORY_DAYS * 24 * 60
            // READING_INTERVAL_MINUTES
        ),
        freq=f"{READING_INTERVAL_MINUTES}min",
        tz="UTC",
    )

    # Define daily operating hours
    hours = timestamps.hour
    minutes = timestamps.minute

    is_open = (hours >= 7) & (hours < 21)

    is_busy = (
        ((hours >= 11) & (hours < 14))
        | ((hours >= 17) & (hours < 20))
    )

    is_cooking = is_busy & (minutes % 30 < 15)

    frames = []

    for sensor in sensors.itertuples(index=False):

        sensor_config = next(
            s for s in ASSETS[sensor.asset_id]["sensors"]
            if s["sensor_id"] == sensor.sensor_id
        )

        mean = sensor_config["mean"]
        std = sensor_config["std"]

        if sensor.asset_id == "REF001":

            # Refrigeration runs throughout the day
            phase = minutes % 30

            if sensor.metric_name == "temperature":
                baseline = np.where(
                    phase < 15,
                    2 + 2 * phase / 15,
                    4 - 2 * (phase - 15) / 15,
                )
            else:
                baseline = np.where(
                    phase >= 15, mean, 0
                )

        elif sensor.metric_name == "temperature":

            # Fryer and oven operating temperatures
            baseline = np.where(
                is_open,
                np.where(is_cooking, mean - 15, mean),
                22,
            )

            # Gradual heating and cooling
            baseline = (
                pd.Series(baseline)
                .ewm(alpha=0.22, adjust=False)
                .mean()
                .to_numpy()
            )

        else:

            # Heater current
            baseline = np.where(
                is_open,
                np.where(
                    is_cooking | (hours == 7),
                    mean,
                    mean * 0.2,
                ),
                0,
            )

        # Add realistic sensor noise
        values = baseline + rng.normal(
            0, std * 0.2, len(timestamps)
        )

        # Ensure current is never negative
        if sensor.metric_name == "current":
            values = np.where(
                baseline == 0,
                0,
                np.maximum(values, 0),
            )

        # Create readings for the current sensor
        frame = pd.DataFrame({
            "customer_id": sensor.customer_id,
            "asset_id": sensor.asset_id,
            "sensor_id": sensor.sensor_id,
            "timestamp": timestamps,
            "metric_value": np.round(values, 2),
        })

        frames.append(frame)

    # Combine readings from all sensors
    telemetry = pd.concat(
        frames,
        ignore_index=True,
    )

    # Write the complete dataset
    telemetry = inject_faults(telemetry)
    write_parquet(telemetry, "telemetry")

    print(f"final readings: {len(telemetry):,}")


if __name__ == "__main__":
    generate_telemetry()