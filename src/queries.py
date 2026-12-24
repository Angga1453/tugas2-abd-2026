"""Query DuckDB untuk dashboard."""
import os
import duckdb
import pandas as pd

DATA_PATH = os.getenv(
    "DATA_PATH",
    "hf://datasets/Dino179/tugas2-abd-2026-dataset/peraturan.parquet",
)


def load(path: str = DATA_PATH) -> pd.DataFrame:
    return duckdb.execute("SELECT * FROM read_parquet(?)", [path]).df()


def saring(df: pd.DataFrame, jenis: list, tahun: tuple, domain: list) -> pd.DataFrame:
    return duckdb.execute(
        "SELECT * FROM df WHERE list_contains(?, jenis) "
        "AND list_contains(?, domain) AND tahun BETWEEN ? AND ?",
        [jenis, domain, tahun[0], tahun[1]],
    ).df()


def hitung(df: pd.DataFrame, kolom: str) -> pd.DataFrame:
    if kolom not in {"tahun", "jenis", "lembaga", "domain"}:
        raise ValueError("kolom tidak dikenal")
    return duckdb.execute(
        f"SELECT {kolom}, COUNT(*) AS jumlah FROM df GROUP BY 1 ORDER BY 2 DESC, 1"
    ).df()
