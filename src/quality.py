import polars as pl

REQUIRED_COLUMNS = {"id", "tanggal", "wilayah", "kategori", "nilai_metrik"}


def validate_and_clean(df: pl.DataFrame) -> pl.DataFrame:
    """Validate schema, normalize types, remove duplicate IDs, and impute nulls."""
    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {sorted(missing)}")

    date_expr = (
        pl.col("tanggal").str.to_date(strict=False)
        if df.schema["tanggal"] == pl.String
        else pl.col("tanggal").cast(pl.Date, strict=False)
    )
    cleaned = df.with_columns(
        pl.col("nilai_metrik").cast(pl.Float64, strict=False),
        date_expr.alias("tanggal"),
        pl.col("wilayah").cast(pl.String, strict=False),
        pl.col("kategori").cast(pl.String, strict=False),
    ).filter(pl.col("id").is_not_null() & pl.col("tanggal").is_not_null())

    cleaned = cleaned.unique(subset=["id"], keep="first", maintain_order=True)
    cleaned = cleaned.with_columns(
        pl.col("wilayah").fill_null("Tidak diketahui"),
        pl.col("kategori").fill_null("Tidak diketahui"),
    )
    median_value = cleaned.filter(
        pl.col("nilai_metrik").is_finite()
    )["nilai_metrik"].median()
    if median_value is None:
        raise ValueError("Tidak ada nilai metrik valid setelah pembersihan")
    cleaned = cleaned.with_columns(pl.col("nilai_metrik").fill_null(median_value))

    invalid = cleaned.filter(
        pl.col("nilai_metrik").is_null()
        | (~pl.col("nilai_metrik").is_finite())
        | (pl.col("nilai_metrik") < 0)
    )
    if invalid.height:
        raise ValueError("nilai_metrik harus berupa angka finite dan tidak negatif")
    return cleaned.sort("tanggal")


def quality_report(df: pl.DataFrame) -> dict[str, int]:
    """Return basic data-quality counts before cleaning."""
    duplicate_ids = df.height - df.select(pl.col("id").n_unique()).item()
    return {
        "rows": df.height,
        "duplicate_ids": duplicate_ids,
        "null_cells": sum(df.null_count().row(0)),
    }
