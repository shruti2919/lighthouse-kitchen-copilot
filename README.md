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

## System architecture

The architecture separates **data ingestion and validation**, **deterministic analytics**, **governed evidence retrieval**, and **LLM orchestration**. The model interprets results; it is not responsible for calculating metrics or deciding tenant permissions.

```mermaid
flowchart TB
    subgraph ING["01 · Ingestion & data contracts"]
        direction TB
        SRC["Synthetic IoT telemetry<br/>Asset metadata · Service history"] --> CONTRACT["PyArrow data contracts<br/>Required fields · Types · Nullability"]
        CONTRACT -->|Valid records| BR[("Bronze · Parquet<br/>Telemetry · Metadata · Service history")]
        CONTRACT -->|Invalid input| REJECT["Reject write · Raise validation error"]
    end

    subgraph ANA["02 · Deterministic analytics"]
        direction TB
        PIPE["Python batch orchestration<br/>Customer iteration · Execution logging"]
        PIPE --> DQ["DuckDB · Data-quality rules<br/>Missing readings · Flatlines"]
        PIPE --> DRIFT["DuckDB · Statistical detection<br/>Active-state baseline · Rolling deviation"]
        DQ --> SILVER[("Silver · Parquet<br/>Data-quality detections")]
        DRIFT --> SCORES[("Gold · Parquet<br/>Drift scores")]
        SILVER --> MERGE["Event consolidation<br/>Deduplicate overlapping windows"]
        SCORES --> MERGE
        MERGE --> EVENTS[("Gold · Parquet<br/>Anomaly event register")]
    end

    subgraph AI["03 · Governed retrieval & AI orchestration"]
        direction TB
        SCOPE["Application-supplied customer scope<br/>Fixed demo tenant"] --> TOOLS
        AGENT["Tool-calling agent · Ollama / Llama 3.1<br/>Bounded loop · Tool allowlist · Evidence prompt"] <-->|Tool calls and evidence| TOOLS["Read-only Python tools<br/>Parameterised SQL · Tenant predicates · Row limits"]
    end

    subgraph UX["04 · Application"]
        direction TB
        UI["Streamlit dashboard & Copilot<br/>Asset selection · Charts · Investigation Q&A"]
    end

    subgraph QA["Cross-cutting · Quality & evaluation"]
        direction TB
        SCHEMA["Schema unit tests"]
        METRICS["Event-level evaluation<br/>Precision · Recall · Detection delay"]
        LLMTEST["LLM integration checks<br/>Numerical evidence · Record IDs · Tenant isolation"]
    end

    BR --> PIPE
    BR -->|Service history| TOOLS
    EVENTS -->|Anomaly evidence| TOOLS
    UI <-->|Question and narrative| AGENT
    BR -->|Telemetry and metadata| UI
    SCORES -->|Computed metrics| UI
    EVENTS -->|Detected events| UI
    CONTRACT -.-> SCHEMA
    EVENTS -.-> METRICS
    TOOLS -.-> LLMTEST
    AGENT -.-> LLMTEST

    classDef source fill:#64748b,color:#fff,stroke:#475569
    classDef contract fill:#0f766e,color:#fff,stroke:#115e59
    classDef bronze fill:#92400e,color:#fff,stroke:#78350f
    classDef silver fill:#475569,color:#fff,stroke:#334155
    classDef gold fill:#a16207,color:#fff,stroke:#854d0e
    classDef compute fill:#1d4ed8,color:#fff,stroke:#1e40af
    classDef ai fill:#6d28d9,color:#fff,stroke:#5b21b6
    classDef guard fill:#0f766e,color:#fff,stroke:#115e59
    classDef app fill:#0369a1,color:#fff,stroke:#075985
    classDef eval fill:#166534,color:#fff,stroke:#14532d
    classDef reject fill:#991b1b,color:#fff,stroke:#7f1d1d
    class SRC source
    class CONTRACT contract
    class BR bronze
    class SILVER silver
    class SCORES,EVENTS gold
    class PIPE,DQ,DRIFT,MERGE compute
    class AGENT ai
    class SCOPE,TOOLS guard
    class UI app
    class SCHEMA,METRICS,LLMTEST eval
    class REJECT reject
```

Solid arrows show application and data flows; dotted arrows show the components exercised by evaluation. The diagram describes the current **local batch prototype**, not a deployed streaming platform. Invalid input is rejected through schema validation; no dead-letter queue or automatic recovery is implemented.

The data pipeline follows a lightweight medallion-inspired pattern: Bronze stores validated source data, Silver stores data-quality detections rather than a fully conformed telemetry layer, and Gold stores statistical scores and consolidated events.

### AI guardrails and trust boundaries

The application supplies the customer identity to a tool factory. The LLM can select a permitted tool and provide an asset identifier, but it cannot select the customer scope or submit arbitrary SQL.

```mermaid
flowchart TD
    Q["User question · Untrusted input"] --> A["LLM proposes tool call"]
    A --> W{"Tool name in allowlist?"}
    W -->|No| DENY["Return tool-not-available result"]
    W -->|Yes| TOOL["Predefined read-only tool<br/>Asset ID argument"]
    CTX["Application context<br/>Fixed customer C001"] --> TOOL
    TOOL --> SQL["Fixed SQL statement<br/>Bind customer ID and asset ID"]
    SQL --> DATA[("Customer-scoped evidence<br/>Anomalies · Sensor health · Service records")]
    DATA --> MSG["ToolMessage · JSON evidence"]
    MSG --> A
    A -->|No further tool calls| CHECK{"Any tool response received?"}
    CHECK -->|Yes| REPORT["Investigation narrative<br/>Evidence prompt · No output validator yet"]
    CHECK -->|No| FALLBACK["Insufficient evidence fallback"]
    A -.->|Six iteration limit| LIMIT["Investigation limit response"]

    classDef guard fill:#0f766e,color:#fff,stroke:#115e59
    classDef model fill:#6d28d9,color:#fff,stroke:#5b21b6
    classDef data fill:#a16207,color:#fff,stroke:#854d0e
    classDef stop fill:#991b1b,color:#fff,stroke:#7f1d1d
    class CTX,W,TOOL,SQL,CHECK guard
    class A,REPORT model
    class DATA data
    class DENY,FALLBACK,LIMIT stop
```

The tool-response check is deliberately basic: the presence of a `ToolMessage` does not establish successful retrieval, sufficient evidence or factual correctness. System-prompt rules are behavioural guidance, not a guaranteed prompt-injection defence. The application currently uses a fixed demo tenant rather than an authenticated identity.

### Engineering controls: implementation vs production hardening

| Engineering concern | Implemented in the prototype | Production hardening |
| --- | --- | --- |
| **Data contracts** | Explicit PyArrow schemas, expected-column checks, non-null checks and safe type conversion at write time | Schema versioning, evolution policy, quarantine and replay |
| **Data quality** | Timestamp-gap detection, exact temperature flatlines, minimum daily sample counts and consecutive-day rolling windows | Late and out-of-order data, duplicate handling, offline sensors, completeness SLAs |
| **Orchestration** | Reusable Python pipeline, per-customer processing, UTC session and execution/row-count logs | Scheduled or streaming execution, retries, checkpoints and atomic publication |
| **Identity and access** | Composite customer/asset/sensor keys; customer scope captured in tool factory; parameterised SQL filters | Authentication, authorisation, storage-level isolation, globally unique asset IDs and ownership history |
| **Agent safety** | Fixed read-only tool set, allowlisted dispatch, bounded six-iteration loop, capped result sets | Mandatory tool sequence where appropriate, total call/time budgets, input validation and adversarial testing |
| **Grounded reporting** | SQL-calculated evidence, retrieved callout records and system instructions against unsupported diagnosis | Typed response contract, citation verification, numerical validation and safe fallback on missing evidence |
| **Evaluation** | Schema tests, event-level precision/recall/delay and partial deterministic LLM integration checks | Independent historical holdout data, regression datasets, tool trajectory assertions and CI evaluation gates |
| **Observability** | Pipeline logging and printed tool names/arguments during local investigations | Structured traces, redacted logs, latency/error metrics, alerting and model version tracking |
| **Reliability** | Repeatable synthetic data generation and full batch recomputation | Incremental idempotent processing, recovery, deployment automation and service-level objectives |

These controls are intentionally proportionate to a portfolio prototype. The right-hand column is a roadmap, not a claim of implemented functionality.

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

A local Llama 3.1 8B model, served through Ollama, uses a bounded Python orchestration loop and LangChain tool calling to retrieve evidence through three predefined, read-only tools:

| Tool | Purpose |
| --- | --- |
| `get_asset_anomalies` | Retrieve equipment-health anomaly events |
| `check_sensor_health` | Retrieve missing-reading and flatline events |
| `get_service_history` | Retrieve previous engineer findings, repair actions and outcomes |

The LLM is used as an interpretation and reporting layer. Numerical evidence is calculated in SQL before retrieval. Historical service records help identify possible explanations, but they do not establish the cause of a new warning.

The agent uses an allowlisted tool set, parameterised SQL, application-supplied customer scope and a bounded tool-calling loop. The tools query fixed Parquet paths and expose no write operation or free-form SQL interface. The system prompt instructs the model not to invent measurements or treat historical findings as confirmed diagnoses. These controls reduce risk but do not guarantee factual output.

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
│   ├── __init__.py
│   ├── check_gaps.py
│   ├── check_flatlines.py
│   ├── check_drift.py
│   └── service_history.py
├── tests/                       # Schema tests and live LLM evaluation
│   ├── test_schema.py
│   └── evaluate_llm.py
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
