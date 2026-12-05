import duckdb

conn = duckdb.connect()

conn.sql("""
    SELECT
        t.customer_id,
        t.asset_id,
        t.sensor_id,
        s.sensor_name,
        s.metric_name,
        s.unit,
        t.timestamp,
        t.metric_value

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
        AND t.asset_id = ?
        AND s.metric_name = ?

    ORDER BY t.timestamp, t.sensor_id

    LIMIT 10

""", params=["C001", "FRY001", "temperature"]).show()

conn.close()