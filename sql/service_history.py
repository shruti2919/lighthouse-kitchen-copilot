QUERY = """
SELECT
    h.callout_id,
    h.customer_id,
    h.asset_id,
    a.asset_type,
    h.service_date,
    h.fault_code,
    h.observed_signature,
    h.engineer_finding,
    h.repair_action,
    h.outcome

FROM read_parquet(
    'data/bronze/service_history.parquet'
) h

JOIN read_parquet(
    'data/bronze/assets.parquet'
) a
    ON h.customer_id = a.customer_id
    AND h.asset_id = a.asset_id

WHERE h.customer_id = ?
    AND a.asset_type = ?

ORDER BY h.service_date DESC
"""


def query_service_history(conn, customer_id, asset_type):

    return conn.execute(
        QUERY,
        [customer_id, asset_type]
    ).fetchdf()