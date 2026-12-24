import pandas as pd
from src.forecast import evaluasi
from src.queries import hitung, load, saring

DF = pd.DataFrame({"jenis": ["UU", "PP", "UU"], "lembaga": ["A", "B", "A"],
                   "tahun": [2001, 2002, 2003], "domain": ["x", "y", "x"]})


def test_load(tmp_path):
    DF.to_parquet(tmp_path / "a.parquet")
    assert len(load(str(tmp_path / "a.parquet"))) == 3


def test_saring():
    assert len(saring(DF, ["UU"], (2002, 2003), ["x", "y"])) == 1


def test_hitung():
    assert hitung(DF, "jenis").iloc[0].tolist() == ["UU", 2]


def test_evaluasi_data_linear():
    hasil = evaluasi(pd.Series(range(12), index=range(2000, 2012)))
    assert hasil["mae_tren"] < 1e-6 and hasil["mae_naif"] == 1
