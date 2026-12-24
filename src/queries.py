"""Query DuckDB yang dipakai dashboard."""
import os

import duckdb
import polars as pl

DATA_PATH = os.getenv("DATA_PATH", "hf://datasets/Dino179/tugas2-abd-2026-dataset/*.parquet")


def muat(path: str = DATA_PATH) -> pl.DataFrame:
    return duckdb.sql("SELECT * FROM read_parquet(?)", params=[path]).pl()


def saring(data: pl.DataFrame, wilayah: list, kategori: list, awal, akhir) -> pl.DataFrame:
    return duckdb.sql(
        "SELECT * FROM data WHERE list_contains(?, wilayah) AND list_contains(?, kategori) "
        "AND tanggal BETWEEN ? AND ? ORDER BY tanggal, id",
        params=[wilayah, kategori, awal, akhir],
    ).pl()


def agregat(data: pl.DataFrame) -> pl.DataFrame:
    return duckdb.sql(
        "SELECT wilayah, COUNT(*) AS jumlah, ROUND(AVG(nilai_metrik), 2) AS rata_rata "
        "FROM data GROUP BY wilayah ORDER BY rata_rata DESC"
    ).pl()
