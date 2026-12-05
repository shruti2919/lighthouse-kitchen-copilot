QUERY = """
WITH sensor_readings AS (

    SELECT
        t.customer_id,
        t.asset_id,
        t.sensor_id,
        s.sensor_name,
        t.timestamp,
        s.expected_interval_minutes,

        LAG(t.timestamp) OVER (
            PARTITION BY
                t.customer_id,
                t.asset_id,
                t.sensor_id
            ORDER BY t.timestamp
        ) AS previous_timestamp

    FROM read_parquet(
        'data/bronze/telemetry.parquet'
    ) t

    JOIN read_parquet(
        'data/bronze/sensors.parquet'
    ) s
        ON t.customer_id = s.customer_id
        AND t.asset_id = s.asset_id
        AND t.sensor_id = s.sensor_id

    WHERE t.customer_id = ?
),

gap_analysis AS (

    SELECT *,
        DATE_DIFF(
            'minute',
            previous_timestamp,
            timestamp
        ) AS gap_minutes

    FROM sensor_readings
)

SELECT
    customer_id,
    asset_id,
    sensor_id,
    sensor_name,
    previous_timestamp,
    timestamp AS next_timestamp,
    gap_minutes,
    expected_interval_minutes,

    CAST(FLOOR(
        gap_minutes / expected_interval_minutes
    ) AS BIGINT) - 1 AS missing_readings

FROM gap_analysis

WHERE gap_minutes > expected_interval_minutes

ORDER BY gap_minutes DESC
"""


def check_gaps(conn, customer_id):

    return conn.execute(
        QUERY, [customer_id]
    ).fetchdf()