import polars as pl
from sklearn.ensemble import IsolationForest
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

# Hanya nilai_metrik: fitur lain acak terhadap anomali dan merusak hasil
FEATURE_COLUMNS = ["nilai_metrik"]


def evaluate_anomaly_model(
    df: pl.DataFrame, sample_size: int = 100_000
) -> dict[str, float | int]:
    """Evaluate Isolation Forest against synthetic ground-truth labels.

    The label is used only as the target and is never included among features.
    Sampling bounds memory use for the demonstration dataset.
    """
    required = {"tanggal", "wilayah", "kategori", "nilai_metrik", "is_anomaly"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Kolom untuk evaluasi model tidak lengkap: {sorted(missing)}")
    if sample_size < 20:
        raise ValueError("sample_size minimal 20")

    sample = df.sample(n=min(sample_size, df.height), seed=42)
    labels = sample["is_anomaly"].cast(pl.Int8).to_numpy()
    if sample.height < 20 or len(set(labels.tolist())) < 2:
        raise ValueError("Evaluasi membutuhkan minimal 20 baris dan dua kelas label")

    features = sample.with_columns(
        pl.col("tanggal").dt.ordinal_day().cast(pl.Float64).alias("hari_dalam_tahun"),
        pl.col("wilayah").cast(pl.Categorical).to_physical().cast(pl.Float64).alias("kode_wilayah"),
        pl.col("kategori").cast(pl.Categorical).to_physical().cast(pl.Float64).alias("kode_kategori"),
    ).select(FEATURE_COLUMNS).to_numpy()

    x_train, x_test, y_train, y_test = train_test_split(
        features, labels, test_size=0.25, random_state=42, stratify=labels
    )
    model = IsolationForest(
        n_estimators=100, contamination=0.001, random_state=42, n_jobs=-1
    )
    model.fit(x_train)
    predicted = (model.predict(x_test) == -1).astype(int)
    return {
        "sample_rows": int(sample.height),
        "train_rows": int(len(y_train)),
        "test_rows": int(len(y_test)),
        "precision": float(precision_score(y_test, predicted, zero_division=0)),
        "recall": float(recall_score(y_test, predicted, zero_division=0)),
        "f1": float(f1_score(y_test, predicted, zero_division=0)),
    }
