import duckdb

from langchain_core.tools import tool


def create_tools(customer_id: str):

    def execute_query(query, params):

        with duckdb.connect() as conn:

            conn.execute("SET TimeZone = 'UTC'")

            df = conn.execute(
                query, params
            ).fetchdf()

            return df.to_json(
                orient="records",
                date_format="iso",
            )

    @tool
    def get_asset_anomalies(asset_id: str) -> str:
        """Retrieve equipment anomaly events for an asset."""

        query = """
            SELECT *
            FROM read_parquet(
                'data/gold/anomaly_events.parquet'
            )
            WHERE customer_id = ?
                AND asset_id = ?
                AND category = 'EQUIPMENT_HEALTH'
            ORDER BY detected_at DESC
            LIMIT 20
        """

        return execute_query(
            query, [customer_id, asset_id]
        )

    @tool
    def check_sensor_health(asset_id: str) -> str:
        """Retrieve detected sensor gaps and flatlines."""

        query = """
            SELECT *
            FROM read_parquet(
                'data/gold/anomaly_events.parquet'
            )
            WHERE customer_id = ?
                AND asset_id = ?
                AND category = 'SENSOR_HEALTH'
            ORDER BY detected_at DESC
            LIMIT 20
        """

        return execute_query(
            query, [customer_id, asset_id]
        )

    @tool
    def get_service_history(asset_id: str) -> str:
        """Retrieve previous engineer findings,
        repairs and outcomes for an asset."""

        query = """
            SELECT *
            FROM read_parquet(
                'data/bronze/service_history.parquet'
            )
            WHERE customer_id = ?
                AND asset_id = ?
            ORDER BY service_date DESC
            LIMIT 10
        """

        return execute_query(
            query, [customer_id, asset_id]
        )

    return [
        get_asset_anomalies,
        check_sensor_health,
        get_service_history,
    ]


if __name__ == "__main__":

    tools = create_tools("C001")

    for selected_tool in tools:

        print(f"\n--- {selected_tool.name} ---")

        print(selected_tool.invoke({
            "asset_id": "REF001"
        }))