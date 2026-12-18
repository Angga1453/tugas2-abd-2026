import polars as pl
import pytest
from src.quality import validate_and_clean


def sample_frame():
    return pl.DataFrame({
        "id": [1, 1, 2, 3],
        "tanggal": ["2026-01-02", "2026-01-02", "2026-01-01", None],
        "wilayah": ["A", "A", None, "B"],
        "kategori": ["X", "X", "Y", "Z"],
        "nilai_metrik": [10.0, 10.0, None, 3.0],
    })


def test_clean_removes_duplicate_invalid_date_and_fills_null():
    result = validate_and_clean(sample_frame())
    assert result.height == 2
    assert result["id"].n_unique() == 2
    assert result["nilai_metrik"].null_count() == 0
    assert result["wilayah"].null_count() == 0


def test_missing_required_column_raises():
    with pytest.raises(ValueError, match="Kolom wajib"):
        validate_and_clean(pl.DataFrame({"id": [1]}))


def test_negative_metric_raises():
    frame = sample_frame().filter(pl.col("id") != 1).with_columns(pl.lit(-1.0).alias("nilai_metrik"))
    with pytest.raises(ValueError, match="tidak negatif"):
        validate_and_clean(frame)
