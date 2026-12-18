import polars as pl
import pytest

from src.model import evaluate_anomaly_model


def labeled_frame():
    size = 200
    return pl.DataFrame({
        "tanggal": [__import__("datetime").date(2026, 1, 1)] * size,
        "wilayah": [f"Wilayah {i % 4}" for i in range(size)],
        "kategori": [f"Kategori {i % 3}" for i in range(size)],
        "nilai_metrik": [100.0 if i % 10 == 0 else 20.0 + (i % 5) for i in range(size)],
        "is_anomaly": [i % 10 == 0 for i in range(size)],
    })


def test_model_returns_train_test_and_metrics():
    result = evaluate_anomaly_model(labeled_frame(), sample_size=200)
    assert result["train_rows"] == 150
    assert result["test_rows"] == 50
    assert 0.0 <= result["precision"] <= 1.0
    assert 0.0 <= result["recall"] <= 1.0
    assert 0.0 <= result["f1"] <= 1.0


def test_model_requires_ground_truth():
    with pytest.raises(ValueError, match="tidak lengkap"):
        evaluate_anomaly_model(pl.DataFrame({"nilai_metrik": [1.0]}))
