import duckdb
import pandas as pd
import logging

from pathlib import Path

from sql.check_gaps import check_gaps
from sql.check_flatlines import check_flatlines
from sql.check_dirft import check_drift
from build_event import build_event_register


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

logger = logging.getLogger(__name__)

SILVER_DIR = Path("data/silver")
GOLD_DIR = Path("data/gold")


def run_pipeline():

    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    GOLD_DIR.mkdir(parents=True, exist_ok=True)

    customers = pd.read_parquet(
        "data/bronze/customers.parquet"
    )

    gaps = []
    flatlines = []
    drift_scores = []

    with duckdb.connect() as conn:

        conn.execute("SET TimeZone = 'UTC'")

        for customer_id in customers["customer_id"]:

            logger.info(
                "Processing customer: %s", customer_id
            )

            gaps.append(
                check_gaps(conn, customer_id)
            )

            flatlines.append(
                check_flatlines(conn, customer_id)
            )

            drift_scores.append(
                check_drift(conn, customer_id)
            )

    outputs = {
        SILVER_DIR / "gaps.parquet": gaps,
        SILVER_DIR / "flatlines.parquet": flatlines,
        GOLD_DIR / "drift_scores.parquet": drift_scores,
    }

    for path, frames in outputs.items():

        result = pd.concat(
            frames, ignore_index=True
        )

        result.to_parquet(path, index=False)

        logger.info(
            "%s: %s records written",
            path.name,
            len(result)
        )
    build_event_register()

    logger.info("Pipeline completed successfully")


if __name__ == "__main__":
    run_pipeline()
    