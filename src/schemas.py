import pyarrow as pa


CUSTOMER_SCHEMA = pa.schema([
    pa.field("customer_id", pa.string(), nullable=False),
    pa.field("customer_name", pa.string(), nullable=False),
])


ASSET_SCHEMA = pa.schema([
    pa.field("customer_id", pa.string(), nullable=False),
    pa.field("asset_id", pa.string(), nullable=False),
    pa.field("asset_type", pa.string(), nullable=False),
])


SENSOR_SCHEMA = pa.schema([
    pa.field("customer_id", pa.string(), nullable=False),
    pa.field("asset_id", pa.string(), nullable=False),
    pa.field("sensor_id", pa.string(), nullable=False),
    pa.field("sensor_name", pa.string(), nullable=False),
    pa.field("metric_name", pa.string(), nullable=False),
    pa.field("unit", pa.string(), nullable=False),
    pa.field("expected_interval_minutes", pa.int32(),
             nullable=False),
])


TELEMETRY_SCHEMA = pa.schema([
    pa.field("customer_id", pa.string(), nullable=False),
    pa.field("asset_id", pa.string(), nullable=False),
    pa.field("sensor_id", pa.string(), nullable=False),
    pa.field("timestamp", pa.timestamp("us", tz="UTC"),
             nullable=False),
    pa.field("metric_value", pa.float64(), nullable=True),
])


SCHEMAS = {
    "customers": CUSTOMER_SCHEMA,
    "assets": ASSET_SCHEMA,
    "sensors": SENSOR_SCHEMA,
    "telemetry": TELEMETRY_SCHEMA,
}
SERVICE_HISTORY_SCHEMA = pa.schema([
    pa.field("callout_id", pa.string(), nullable=False),
    pa.field("customer_id", pa.string(), nullable=False),
    pa.field("asset_id", pa.string(), nullable=False),
    pa.field("service_date", pa.date32(), nullable=False),
    pa.field("fault_code", pa.string(), nullable=False),
    pa.field("observed_signature", pa.string(), nullable=False),
    pa.field("engineer_finding", pa.string(), nullable=False),
    pa.field("repair_action", pa.string(), nullable=False),
    pa.field("outcome", pa.string(), nullable=False),
])

SCHEMAS["service_history"] = SERVICE_HISTORY_SCHEMA