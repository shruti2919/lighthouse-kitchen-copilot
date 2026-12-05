import streamlit as st
import duckdb

from agent import investigate


st.set_page_config(
    page_title="Lighthouse Asset Copilot",
    page_icon="💡",
    layout="wide",
)

CUSTOMER_ID = "C001"


# ----------------------------------------
# Data access layer
# ----------------------------------------

def query_data(query, params):

    with duckdb.connect() as conn:

        conn.execute("SET TimeZone = 'UTC'")

        return conn.execute(
            query, params
        ).fetchdf()


# ----------------------------------------
# Sidebar - Asset selection
# ----------------------------------------

st.title("💡 Lighthouse Asset Copilot")

st.caption(
    "Kitchen equipment monitoring and predictive maintenance"
)

st.sidebar.header("Asset selection")

st.sidebar.write(f"Customer: {CUSTOMER_ID}")

assets = query_data("""
    SELECT asset_id, asset_type
    FROM read_parquet('data/bronze/assets.parquet')
    WHERE customer_id = ?
    ORDER BY asset_id
""", [CUSTOMER_ID])

if assets.empty:
    st.warning("No assets available.")
    st.stop()

asset_id = st.sidebar.selectbox(
    "Select equipment",
    assets["asset_id"].tolist(),
)

asset_type = assets.loc[
    assets["asset_id"] == asset_id,
    "asset_type"
].iloc[0]

st.header(f"{asset_id} — {asset_type.title()}")


# ----------------------------------------
# Load sensors and anomaly events
# ----------------------------------------

sensors = query_data("""
    SELECT *
    FROM read_parquet('data/bronze/sensors.parquet')
    WHERE customer_id = ?
        AND asset_id = ?
""", [CUSTOMER_ID, asset_id])


events = query_data("""
    SELECT *
    FROM read_parquet('data/gold/anomaly_events.parquet')
    WHERE customer_id = ?
        AND asset_id = ?
    ORDER BY detected_at DESC
""", [CUSTOMER_ID, asset_id])


sensor_events = events[
    events["category"] == "SENSOR_HEALTH"
]

equipment_events = events[
    events["category"] == "EQUIPMENT_HEALTH"
]


# ----------------------------------------
# Equipment overview
# ----------------------------------------

col1, col2, col3 = st.columns(3)

col1.metric("Sensors", len(sensors))

col2.metric("Sensor health events", len(sensor_events))

col3.metric("Equipment warnings", len(equipment_events))

if not equipment_events.empty:
    st.warning("Equipment anomalies detected in historical data.")

elif not sensor_events.empty:
    st.warning("Sensor health issues detected in historical data.")

else:
    st.success("No anomaly events detected in available data.")


# ----------------------------------------
# Dashboard tabs
# ----------------------------------------

tab1, tab2, tab3, tab4 = st.tabs([
    "Telemetry",
    "Anomaly Events",
    "Drift Analysis",
    "Service History",
])


# ----------------------------------------
# Tab 1 - Telemetry
# ----------------------------------------

with tab1:

    st.subheader("Sensor readings")

    if sensors.empty:

        st.info("No sensors available.")

    else:

        sensor_name = st.selectbox(
            "Select sensor",
            sensors["sensor_name"].tolist(),
        )

        selected_sensor = sensors[
            sensors["sensor_name"] == sensor_name
        ].iloc[0]

        sensor_id = selected_sensor["sensor_id"]

        telemetry = query_data("""
            SELECT timestamp, metric_value
            FROM read_parquet(
                'data/bronze/telemetry.parquet'
            )
            WHERE customer_id = ?
                AND asset_id = ?
                AND sensor_id = ?
            ORDER BY timestamp
        """, [CUSTOMER_ID, asset_id, sensor_id])

        st.write(f"Measurement unit: {selected_sensor['unit']}")

        st.line_chart(
            telemetry,
            x="timestamp",
            y="metric_value",
        )

        st.dataframe(
            telemetry.tail(20),
            hide_index=True,
        )


# ----------------------------------------
# Tab 2 - Anomaly events
# ----------------------------------------

with tab2:

    st.subheader("Detected anomaly events")

    if events.empty:

        st.info("No anomaly events detected.")

    else:

        st.dataframe(
            events[[
                "sensor_id",
                "event_type",
                "category",
                "start_time",
                "end_time",
                "detected_at",
                "evidence_value",
                "evidence_metric",
            ]],
            hide_index=True,
        )


# ----------------------------------------
# Tab 3 - Drift analysis
# ----------------------------------------

with tab3:

    st.subheader("Equipment degradation analysis")

    drift = query_data("""
        SELECT *
        FROM read_parquet(
            'data/gold/drift_scores.parquet'
        )
        WHERE customer_id = ?
            AND asset_id = ?
        ORDER BY reading_date
    """, [CUSTOMER_ID, asset_id])

    if drift.empty:

        st.info(
            "Drift analysis is not available for this asset."
        )

    else:

        st.line_chart(
            drift,
            x="reading_date",
            y=["daily_avg", "rolling_avg", "baseline_avg"],
        )

        latest = drift.iloc[-1]

        st.metric(
            "Latest daily deviation",
            f"{latest['deviation_pct']:.2f}%",
        )

        st.write(f"Latest daily status: {latest['status']}")

        st.dataframe(
            drift,
            hide_index=True,
        )


# ----------------------------------------
# Tab 4 - Service history
# ----------------------------------------

with tab4:

    st.subheader("Historical engineer records")

    history = query_data("""
        SELECT
            callout_id,
            service_date,
            fault_code,
            observed_signature,
            engineer_finding,
            repair_action,
            outcome
        FROM read_parquet(
            'data/bronze/service_history.parquet'
        )
        WHERE customer_id = ?
            AND asset_id = ?
        ORDER BY service_date DESC
    """, [CUSTOMER_ID, asset_id])

    if history.empty:

        st.info("No historical service records available.")

    else:

        st.dataframe(
            history,
            hide_index=True,
        )


# ----------------------------------------
# AI Copilot
# ----------------------------------------

st.divider()

st.header("🤖 AI Asset Copilot")

st.caption(
    "Ask questions about equipment warnings, "
    "sensor health and previous repairs."
)

# Keep separate chat history for each asset
chat_key = f"chat_{CUSTOMER_ID}_{asset_id}"

if chat_key not in st.session_state:
    st.session_state[chat_key] = []

messages = st.session_state[chat_key]


# Display previous messages
for message in messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# Receive customer question
question = st.chat_input(
    f"Ask about {asset_id}..."
)

if question:

    messages.append({
        "role": "user",
        "content": question,
    })

    with st.chat_message("user"):

        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner("Investigating equipment data..."):

            try:

                response = investigate(
                    question=f"""
                    Selected asset: {asset_id}
                    Asset type: {asset_type}

                    Customer question: {question}
                    """,
                    customer_id=CUSTOMER_ID,
                )

                st.markdown(response)

                messages.append({
                    "role": "assistant",
                    "content": response,
                })

            except Exception:

                st.error(
                    "Investigation failed. "
                    "Check Ollama and the application logs."
                )


st.divider()

st.caption(
    "Prototype using synthetic telemetry and service records. "
    "Anomaly warnings require engineer validation."
)