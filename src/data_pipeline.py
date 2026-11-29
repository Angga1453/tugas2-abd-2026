from pathlib import Path

import duckdb
import polars as pl


def generate_demo_data(row_count: int = 1_200_000) -> pl.DataFrame:
    con = duckdb.connect()
    query = """
        SELECT
            ('Wilayah ' || CAST((range % 8 + 1) AS VARCHAR)) AS wilayah,
            range AS id,
            DATE '2024-01-01' + CAST((range % 1095) AS INTEGER) * INTERVAL 1 DAY AS tanggal,
            ROUND(
                20.0
                + (range % 15) * 1.1
                + (range % 3)
                + CASE WHEN range % 997 = 0 THEN 18.0 ELSE 0.0 END,
                2
            ) AS nilai_metrik,
            CASE
                WHEN range % 7 = 0 THEN 'Kategori A'
                WHEN range % 7 IN (1, 2) THEN 'Kategori B'
                ELSE 'Kategori C'
            END AS kategori
        FROM range(?);
    """
    try:
        relation = con.sql(query, params=[row_count])
        return relation.pl()
    except AttributeError:
        con.execute(query, [row_count])
        return pl.from_arrow(con.to_arrow_table())
    finally:
        con.close()


def save_parquet(df: pl.DataFrame, destination: str) -> None:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(path)
