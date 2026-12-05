QUERY = """
WITH rolling_stats AS (

    SELECT
        t.customer_id,
        t.asset_id,
        t.sensor_id,
        s.sensor_name,
        t.timestamp,
        t.metric_value,
        s.expected_interval_minutes,

        COUNT(t.metric_value) OVER w AS reading_count,

        MIN(t.timestamp) OVER w AS window_start,

        MIN(t.metric_value) OVER w AS min_value,

        MAX(t.metric_value) OVER w AS max_value,

        STDDEV_POP(t.metric_value) OVER w AS rolling_std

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
        AND s.metric_name = 'temperature'

    WINDOW w AS (
        PARTITION BY
            t.customer_id,
            t.asset_id,
            t.sensor_id
        ORDER BY t.timestamp
        ROWS BETWEEN 5 PRECEDING AND CURRENT ROW
    )
)

SELECT
    customer_id,
    asset_id,
    sensor_id,
    sensor_name,
    window_start,
    timestamp AS window_end,
    metric_value,
    rolling_std,
    'FLATLINE' AS fault_type

FROM rolling_stats

WHERE reading_count = 6
    AND max_value = min_value
    AND DATE_DIFF(
        'minute', window_start, timestamp
    ) = 5 * expected_interval_minutes

ORDER BY timestamp
"""


def check_flatlines(conn, customer_id):

    return conn.execute(
        QUERY, [customer_id]
    ).fetchdf()