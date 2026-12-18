import polars as pl

from src.data_pipeline import generate_demo_data
from src.queries import deteksi_anomali_iqr_polars, hitung_moving_average_polars


def test_generate_demo_data_schema():
    df = generate_demo_data(10_000)
    assert df.height == 10_000
    assert set(df.columns) == {
        "id", "tanggal", "wilayah", "kategori", "nilai_metrik", "is_anomaly"
    }


def test_moving_average_adds_column():
    df = pl.DataFrame({"rata_nilai": [1.0, 2.0, 3.0, 4.0]})
    result = hitung_moving_average_polars(df, window_size=2)
    assert "ma_2d" in result.columns


def test_iqr_marks_boolean_outlier_column():
    df = pl.DataFrame({"nilai_metrik": [10.0, 11.0, 12.0, 13.0, 100.0]})
    result = deteksi_anomali_iqr_polars(df)
    assert "is_outlier" in result.columns
    assert result["is_outlier"].dtype == pl.Boolean
