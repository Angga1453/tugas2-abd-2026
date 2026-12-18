from pathlib import Path

import duckdb
import polars as pl


def generate_demo_data(row_count: int = 1_200_000) -> pl.DataFrame:
    """Generate deterministic synthetic operational metrics with anomaly ground truth.

    This in-memory helper is intended for small tests and local fallback only.
    For the full dataset, use scripts/build_dataset.py to write Parquet directly.
    """
    if row_count < 1:
        raise ValueError("row_count harus lebih besar dari nol")

    con = duckdb.connect()
    query = """
        SELECT
            range::BIGINT AS id,
            DATE '2024-01-01' + (range % 1095)::INTEGER AS tanggal,
            'Wilayah ' || ((range % 8) + 1)::VARCHAR AS wilayah,
            CASE
                WHEN range % 7 = 0 THEN 'Kategori A'
                WHEN range % 7 IN (1, 2) THEN 'Kategori B'
                ELSE 'Kategori C'
            END AS kategori,
            ROUND(
                20.0 + (range % 15) * 1.1 + (range % 3)
                + CASE WHEN range % 997 = 0 THEN 35.0 ELSE 0.0 END,
                2
            ) AS nilai_metrik,
            (range % 997 = 0)::BOOLEAN AS is_anomaly
        FROM range(?)
    """
    try:
        arrow_table = con.sql(query, params=[row_count]).to_arrow_table()
        return pl.from_arrow(arrow_table)
    finally:
        con.close()


def save_parquet(df: pl.DataFrame, destination: str) -> None:
    """Persist a Polars DataFrame as compressed Parquet."""
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(path, compression="zstd")
