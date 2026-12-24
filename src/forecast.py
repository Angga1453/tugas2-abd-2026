"""Prakiraan jumlah peraturan per tahun, dinilai dengan MAE."""
import numpy as np
import pandas as pd


def _tren(y: np.ndarray) -> float:
    b, a = np.polyfit(np.arange(len(y)), y, 1)
    return max(0.0, a + b * len(y))


def evaluasi(tahunan: pd.Series, jendela: int = 5, uji: int = 5) -> dict | None:
    """Walk-forward: tiap tahun uji hanya memakai tahun-tahun sebelumnya."""
    s = tahunan.sort_index()
    if len(s) == 0:
        return None
    s = s.reindex(range(s.index.min(), s.index.max() + 1), fill_value=0)
    if len(s) < jendela + uji:
        return None
    y = s.to_numpy(float)
    awal = range(len(y) - uji, len(y))
    tren = np.mean([abs(y[i] - _tren(y[i - jendela:i])) for i in awal])
    naif = np.mean([abs(y[i] - y[i - 1]) for i in awal])
    return {"mae_tren": float(tren), "mae_naif": float(naif),
            "tahun_depan": int(s.index.max()) + 1, "prakiraan": _tren(y[-jendela:])}
