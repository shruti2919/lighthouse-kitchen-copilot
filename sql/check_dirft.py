QUERY = """
WITH daily_stats AS (

    SELECT
        t.customer_id,
        t.asset_id,
        t.sensor_id,
        CAST(t.timestamp AS DATE) AS reading_date,

        AVG(t.metric_value) AS daily_avg,
        COUNT(*) AS reading_count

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
        AND s.sensor_name = 'compressor_current'
        AND t.metric_value > 1.0

    GROUP BY
        t.customer_id,
        t.asset_id,
        t.sensor_id,
        reading_date

    HAVING COUNT(*) >= 100
),

baseline AS (

    SELECT
        customer_id,
        asset_id,
        sensor_id,
        AVG(daily_avg) AS baseline_avg

    FROM daily_stats

    WHERE reading_date >= DATE '2026-11-04'
        AND reading_date < DATE '2026-11-18'

    GROUP BY
        customer_id,
        asset_id,
        sensor_id

    HAVING COUNT(*) = 14
),

rolling_stats AS (

    SELECT *,

        AVG(daily_avg) OVER w AS rolling_avg,

        COUNT(*) OVER w AS window_days,

        MIN(reading_date) OVER w AS window_start

    FROM daily_stats

    WINDOW w AS (
        PARTITION BY
            customer_id,
            asset_id,
            sensor_id
        ORDER BY reading_date
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    )
),

deviation AS (

    SELECT
        r.customer_id,
        r.asset_id,
        r.sensor_id,
        r.reading_date,
        r.daily_avg,
        b.baseline_avg,
        r.rolling_avg,

        (
            (r.rolling_avg - b.baseline_avg)
            / NULLIF(b.baseline_avg, 0)
        ) * 100 AS deviation_pct

    FROM rolling_stats r

    JOIN baseline b
        ON r.customer_id = b.customer_id
        AND r.asset_id = b.asset_id
        AND r.sensor_id = b.sensor_id

    WHERE r.window_days = 3
        AND DATE_DIFF(
            'day', r.window_start, r.reading_date
        ) = 2
        AND r.reading_date >= DATE '2026-11-18'
)

SELECT
    customer_id,
    asset_id,
    sensor_id,
    reading_date,

    ROUND(daily_avg, 2) AS daily_avg,
    ROUND(baseline_avg, 2) AS baseline_avg,
    ROUND(rolling_avg, 2) AS rolling_avg,
    ROUND(deviation_pct, 2) AS deviation_pct,

    CASE
        WHEN deviation_pct >= 20
            THEN 'WARNING'
        ELSE 'NORMAL'
    END AS status

FROM deviation

ORDER BY reading_date
"""


def check_drift(conn, customer_id):

    return conn.execute(
        QUERY, [customer_id]
    ).fetchdf()