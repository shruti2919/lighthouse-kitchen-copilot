# Lighthouse Kitchen Asset Copilot

An end-to-end prototype for commercial kitchen equipment monitoring, explainable anomaly detection and AI-assisted maintenance investigations.

The application transforms simulated IoT telemetry into actionable maintenance events and combines computed analytical evidence with historical engineer findings to help users investigate potential equipment faults.

Built with **Python, SQL, DuckDB, Apache Parquet, LangChain, Ollama and Streamlit**.

> Independent portfolio project using synthetic telemetry and fictional maintenance records. It is not affiliated with a commercial equipment provider and does not represent a deployed production system.

## Business problem

Commercial kitchens depend on equipment such as fryers, ovens and refrigeration units. Equipment breakdowns can disrupt operations, while missing or unreliable sensor readings can make emerging problems difficult to identify.

Lighthouse explores how a data-driven maintenance system can:

- Identify missing readings, stuck sensors and gradual changes in equipment behaviour.
- Consolidate repeated detections into actionable anomaly events rather than individual alerts.
- Retrieve previous engineer findings and repair outcomes to support investigations.
- Generate evidence-based maintenance explanations without relying on an LLM to calculate analytical metrics.

## Architecture

```mermaid
flowchart TD
    A[Simulated equipment telemetry] --> B[Bronze: validated raw Parquet data]
    M[Customer, asset and sensor metadata] --> B
    H[Synthetic engineer service records] --> B
    B --> C[Python orchestration and DuckDB SQL]
    C --> D[Silver: gaps and flatline detections]
    C --> E[Gold: drift scores]
    D --> F[Gold: consolidated anomaly events]
    E --> F
    F --> G[Customer-scoped read-only tools]
    B --> G
    G <--> I[LLM investigation agent]
    I --> J[Streamlit dashboard and Copilot]
    B --> J
    E --> J
    F --> J
    F --> K[Event-level evaluation]
    I --> L[LLM evaluation]
```

The pipeline follows a lightweight medallion-inspired structure. Bronze stores validated raw data and metadata, Silver contains data-quality detection results, and Gold stores analytical scores and consolidated events. This local implementation is intended to demonstrate the processing pattern, not reproduce a managed lakehouse platform.

## Key features

### 1. Telemetry and data engineering

The simulator generates 30 days of five-minute sensor readings for two customers and three equipment types: fryers, combi ovens and refrigeration units. It models simplified operating schedules and equipment cycles, with intentionally injected anomalies.

Explicit PyArrow schemas enforce data types and required fields. Telemetry is stored in Parquet and processed using DuckDB SQL, including joins, aggregations and window functions. A reusable Python pipeline manages execution, logging and analytical outputs.

### 2. Explainable anomaly detection

| Detection | Method | Interpretation |
| --- | --- | --- |
| Missing readings | Compare adjacent timestamps using SQL `LAG` and the expected sampling interval | Potential data delivery or connectivity issue |
| Sensor flatline | Identify six consecutive, equally spaced temperature readings with identical values | Potential stuck sensor or repeated measurement |
| Compressor current drift | Compare a three-day rolling average of active current against a 14-day baseline | Potential change in equipment operating behaviour |

The demonstration flags positive current deviation of at least 20%. Inactive compressor readings are excluded from the baseline and daily averages to reduce distortion from normal on/off cycles.

These are transparent, rule-based and statistical detection methods, not a trained failure-prediction model. Thresholds are illustrative and require calibration against real equipment data.

### 3. Anomaly event register

Overlapping flatline windows and consecutive daily drift warnings are consolidated into events. Each event contains customer, asset and sensor identifiers, event type, category, timestamps and numerical evidence.

The register distinguishes between sensor-health events and potential equipment-health warnings. It provides a common interface for dashboard reporting, investigation tools and event-level evaluation.

### 4. AI-assisted investigation

A local Llama 3.1 8B model, served through Ollama, uses LangChain tool calling to retrieve evidence through three predefined, read-only tools:

| Tool | Purpose |
| --- | --- |
| `get_asset_anomalies` | Retrieve equipment-health anomaly events |
| `check_sensor_health` | Retrieve missing-reading and flatline events |
| `get_service_history` | Retrieve previous engineer findings, repair actions and outcomes |

The LLM is used as an interpretation and reporting layer. Numerical evidence is calculated in SQL before retrieval. Historical service records help identify possible explanations, but they do not establish the cause of a new warning.

The agent uses an allowlisted tool set, parameterised SQL, application-supplied customer scope and a bounded tool-calling loop. The system prompt instructs the model not to invent measurements or treat historical findings as confirmed diagnoses. These controls reduce risk but do not guarantee factual output.

### 5. Interactive dashboard

The Streamlit application provides asset and sensor selection, telemetry charts, anomaly event tables, compressor drift analysis, historical service records and an AI investigation chat interface.

## Evaluation

The project separates detection evaluation from LLM evaluation.

- **Anomaly detection:** Match detected events to injected ground truth using customer, asset, sensor, event type and time overlap. Calculate precision, recall and detection delay.
- **Data contracts:** Pytest checks schema validation, required fields and invalid input types.
- **LLM integration:** Verify customer-scoped retrieval, absence of unexpected anomalies for the control customer, and whether generated responses include the expected numerical evidence and historical callout IDs.

The demo contains three deliberately injected fault scenarios: a temperature flatline, missing oven telemetry and increasing compressor current. These are controlled test cases, not evidence of real-world predictive accuracy. The LLM checks are partial deterministic checks, not comprehensive hallucination or groundedness validation.

## Repository structure

```text
lighthouse-kitchen-copilot/
├── src/                         # Configuration, data contracts and simulation
│   ├── config.py
│   ├── schemas.py
│   ├── storage.py
│   ├── generate_metadata.py
│   ├── simulate_telemetry.py
│   ├── inject_faults.py
│   └── generate_service_history.py
├── sql/                         # Reusable SQL analytics and retrieval
│   ├── check_gaps.py
│   ├── check_flatlines.py
│   ├── check_drift.py
│   └── service_history.py
├── tests/                       # Schema tests and live LLM evaluation
├── data/                        # Generated locally; not committed
│   ├── bronze/
│   ├── silver/
│   └── gold/
├── run_pipeline.py              # Analytical pipeline orchestration
├── build_events.py              # Event consolidation
├── evaluate_anomalies.py        # Event-level evaluation
├── tools.py                     # Customer-scoped LLM tools
├── agent.py                     # Tool-calling investigation loop
├── app.py                       # Streamlit interface
├── pytest.ini
├── requirements.txt
└── README.md
```

## Getting started

### Prerequisites

- Python and [uv](https://docs.astral.sh/uv/)
- [Ollama](https://ollama.com/) installed locally
- Sufficient memory to run the Llama 3.1 8B model

Run the following commands from the repository root. The virtual environment activation command is for Windows PowerShell.

### 1. Install dependencies

```powershell
uv venv
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
```

### 2. Generate the synthetic datasets and run the pipeline

```powershell
python src/generate_metadata.py
python src/simulate_telemetry.py
python src/generate_service_history.py
python run_pipeline.py
```

This creates the local Parquet datasets, including `data/gold/anomaly_events.parquet`.

### 3. Set up the local LLM

Start Ollama if it is not already running, then pull the model:

```powershell
ollama pull llama3.1:8b
```

No hosted LLM API key is required for this configuration.

### 4. Run the tests

```powershell
python -m pytest -v
python evaluate_anomalies.py
python -m pytest tests/evaluate_llm.py -v -s
```

The final command requires Ollama and the generated datasets. The live LLM evaluation is intentionally separate from the default unit-test run.

### 5. Launch the dashboard

```powershell
python -m streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501).

To run the investigation agent without the dashboard, use `python agent.py`.

## Example investigation

Select refrigeration asset `REF001` for customer `C001` and ask:

> Why has my refrigeration unit generated a warning? Check sensor health and previous maintenance records, and recommend the next action.

The intended investigation retrieves the computed compressor current deviation, checks for detected sensor-health issues and retrieves relevant historical service records. Previous incidents involving condenser blockage and fan malfunction can be presented as possible explanations, with an engineer inspection recommended to establish the actual cause.

Other demonstration questions:

- Why is the fryer temperature sensor reporting constant values?
- How many oven sensor readings are missing?
- Generate a maintenance investigation report with numerical evidence and relevant service callout IDs.

## Engineering decisions and limitations

| Decision | Rationale and trade-off |
| --- | --- |
| DuckDB and Parquet | Lightweight local analytics with SQL window functions; no distributed infrastructure required for the prototype. |
| Statistical detection | Explainable thresholds and baselines that can be inspected by engineers; not a validated predictor of failure. |
| SQL-based retrieval | Structured service records can be retrieved without introducing an unnecessary vector database. |
| Customer-scoped tools | Customer identity is supplied by the application rather than the LLM. The demo uses a hardcoded customer, not production authentication. |
| Local LLM | Runs without a hosted API key; tool selection and answer quality can vary. |
| Batch processing | Recomputes analytical outputs from historical data; live ingestion, incremental processing and alert lifecycle management are not implemented. |

## Future improvements

- Introduce streaming ingestion, late-arriving data handling and incremental lakehouse transformations, for example using Microsoft Fabric or a comparable platform.
- Introduce globally unique physical asset identifiers, ownership history and authenticated tenant-level access controls.
- Build a feedback loop linking telemetry alerts to actual engineer findings, repair outcomes and confirmed failures.
- Calibrate detection thresholds and evaluate on independent historical data across equipment types and operating conditions.
- Add stronger tool-execution validation, structured LLM outputs, adversarial tests and conversation-aware investigation.
- Introduce orchestration, observability, CI/CD and deployment infrastructure as the system moves towards production.

---

**Project focus:** Data engineering, IoT time-series analytics, explainable anomaly detection and practical LLM application engineering.
