"""
Merge the five monthly NYC Yellow Taxi Parquet files into ONE Parquet file.

Put this script in the same folder as:
    yellow_tripdata_2025-01.parquet
    yellow_tripdata_2025-02.parquet
    yellow_tripdata_2025-03.parquet
    yellow_tripdata_2025-04.parquet
    yellow_tripdata_2025-05.parquet

Install DuckDB first:
    pip install duckdb

Run:
    python merge_yellow_taxi_files.py

The output is:
    yellow_tripdata_2025-01_to_05_merged.parquet

All original trip rows and columns are retained. If monthly schemas differ,
union_by_name=True aligns columns by name and fills absent columns with NULL.
Rows are sorted by pickup datetime.
"""

from pathlib import Path
import duckdb

DATA_DIR = Path(__file__).resolve().parent

FILES = [
    DATA_DIR / "yellow_tripdata_2025-01.parquet",
    DATA_DIR / "yellow_tripdata_2025-02.parquet",
    DATA_DIR / "yellow_tripdata_2025-03.parquet",
    DATA_DIR / "yellow_tripdata_2025-04.parquet",
    DATA_DIR / "yellow_tripdata_2025-05.parquet",
]

OUTPUT_FILE = DATA_DIR / "yellow_tripdata_2025-01_to_05_merged.parquet"
PICKUP_COLUMN = "tpep_pickup_datetime"


def sql_quote(path: Path) -> str:
    """Safely quote a file path for a DuckDB SQL string literal."""
    return "'" + str(path).replace("\\", "/").replace("'", "''") + "'"


def main():
    missing = [path.name for path in FILES if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            "These input files were not found in the script folder:\n"
            + "\n".join(missing)
            + "\n\nPut the script beside all five Parquet files, "
              "or update DATA_DIR in the script."
        )

    file_list_sql = "[" + ", ".join(sql_quote(path) for path in FILES) + "]"
    output_sql = sql_quote(OUTPUT_FILE)

    con = duckdb.connect()

    # Read all monthly files as one logical table, align any differing
    # monthly schemas by column name, and write one physically merged file.
    query = f"""
        COPY (
            SELECT *
            FROM read_parquet({file_list_sql}, union_by_name = true)
            ORDER BY "{PICKUP_COLUMN}"
        )
        TO {output_sql}
        (FORMAT PARQUET, COMPRESSION ZSTD);
    """

    print("Merging files:")
    for path in FILES:
        print(f"  {path.name}")

    con.execute(query)

    # Verify output row count and report its size.
    row_count = con.execute(
        f"SELECT COUNT(*) FROM read_parquet({output_sql})"
    ).fetchone()[0]

    columns = con.execute(
        f"DESCRIBE SELECT * FROM read_parquet({output_sql})"
    ).fetchall()

    con.close()

    print("\nMerge completed successfully.")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Rows: {row_count:,}")
    print(f"Columns: {len(columns)}")
    print(f"File size: {OUTPUT_FILE.stat().st_size / (1024**3):.2f} GB")


if __name__ == "__main__":
    main()
