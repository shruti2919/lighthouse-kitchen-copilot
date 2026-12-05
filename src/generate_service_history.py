import pandas as pd

from storage import write_parquet


def generate_service_history():

    records = [
        {
            "callout_id": "JOB001",
            "customer_id": "C001",
            "asset_id": "REF001",
            "service_date": "2026-08-12",
            "fault_code": "CONDENSER_BLOCKAGE",
            "observed_signature":
                "Gradual increase in compressor current",
            "engineer_finding":
                "Condenser blocked with dust and grease",
            "repair_action":
                "Cleaned condenser",
            "outcome":
                "Compressor current returned to normal",
        },
        {
            "callout_id": "JOB002",
            "customer_id": "C001",
            "asset_id": "REF001",
            "service_date": "2026-05-16",
            "fault_code": "FAN_FAILURE",
            "observed_signature":
                "Increasing compressor current and air temperature",
            "engineer_finding":
                "Condenser fan malfunction",
            "repair_action":
                "Replaced condenser fan",
            "outcome":
                "Normal cooling performance restored",
        },
        {
            "callout_id": "JOB003",
            "customer_id": "C001",
            "asset_id": "FRY001",
            "service_date": "2026-07-20",
            "fault_code": "SENSOR_FAILURE",
            "observed_signature":
                "Temperature sensor reporting constant values",
            "engineer_finding":
                "Faulty temperature probe",
            "repair_action":
                "Replaced temperature probe",
            "outcome":
                "Temperature variation restored",
        },
        {
            "callout_id": "JOB004",
            "customer_id": "C001",
            "asset_id": "OVN001",
            "service_date": "2026-09-10",
            "fault_code": "CONNECTIVITY_FAILURE",
            "observed_signature":
                "Intermittent missing telemetry readings",
            "engineer_finding":
                "Unstable gateway network connection",
            "repair_action":
                "Restored network connection",
            "outcome":
                "Telemetry reporting resumed",
        },
        {
            "callout_id": "JOB005",
            "customer_id": "C002",
            "asset_id": "REF001",
            "service_date": "2026-06-15",
            "fault_code": "COMPRESSOR_FAILURE",
            "observed_signature":
                "Persistent increase in compressor current",
            "engineer_finding":
                "Compressor mechanical degradation",
            "repair_action":
                "Replaced compressor",
            "outcome":
                "Normal operation restored",
        },
    ]

    df = pd.DataFrame(records)

    df["service_date"] = pd.to_datetime(
        df["service_date"]
    ).dt.date

    write_parquet(df, "service_history")


if __name__ == "__main__":
    generate_service_history()