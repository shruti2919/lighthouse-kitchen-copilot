import pyarrow as pa
import pyarrow.parquet as pq

from config import BRONZE_DIR
from schemas import SCHEMAS


def write_parquet(df, table_name):

    schema = SCHEMAS[table_name]

    expected_columns = set(schema.names)
    actual_columns = set(df.columns)

    missing = expected_columns - actual_columns
    unexpected = actual_columns - expected_columns

    if missing or unexpected:
        raise ValueError(
            f"Schema mismatch for {table_name}. "
            f"Missing: {missing}, "
            f"Unexpected: {unexpected}"
        )

    # Validate mandatory fields
    for field in schema:
        if not field.nullable:
            if df[field.name].isna().any():
                raise ValueError(
                    f"Null values found in {field.name}"
                )

    # Convert DataFrame using the expected schema
    table = pa.Table.from_pandas(
        df,
        schema=schema,
        preserve_index=False,
        safe=True,
    )

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    path = BRONZE_DIR / f"{table_name}.parquet"

    pq.write_table(
        table,
        path,
        compression="snappy",
    )

    print(f"{table_name}: {table.num_rows:,} rows written")