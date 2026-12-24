from datetime import date

import polars as pl

from src.queries import agregat, muat, saring

DATA = pl.DataFrame({"id": [1, 2, 3], "tanggal": [date(2024, 1, d) for d in (1, 2, 3)],
                     "wilayah": ["A", "B", "A"], "kategori": ["x", "x", "y"],
                     "nilai_metrik": [1.0, 2.0, 3.0]})


def test_muat(tmp_path):
    DATA.write_parquet(tmp_path / "a.parquet")
    assert muat(str(tmp_path / "a.parquet")).height == 3


def test_saring():
    assert saring(DATA, ["A"], ["x"], date(2024, 1, 1), date(2024, 1, 3)).height == 1


def test_agregat():
    assert agregat(DATA).row(0) == ("A", 2, 2.0)
