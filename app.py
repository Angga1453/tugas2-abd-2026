from datetime import date
from pathlib import Path
import os
import shutil
import urllib.request

import duckdb
import polars as pl
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_pipeline import generate_demo_data
from src.queries import deteksi_anomali_iqr_polars, hitung_moving_average_polars
from src.quality import validate_and_clean
from src.model import evaluate_anomaly_model


st.set_page_config(
    page_title="Dashboard Pemantauan Metrik Operasional",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("📊 Dashboard Pemantauan Metrik Operasional Indonesia")
st.caption(
    "Produk data interaktif — Tugas 2 Analisis Big Data. "
    "Dataset demonstrasi bersifat sintetis, bukan statistik resmi."
)


def resolve_dataset_path() -> Path | None:
    """Resolve a local Parquet file or download a public Parquet URL to temporary storage."""
    local_path = Path(
        os.getenv("DATASET_PARQUET_PATH", "data/processed/metrik_operasional.parquet")
    )
    if local_path.is_file():
        return local_path

    dataset_url = os.getenv("DATASET_PARQUET_URL", "").strip()
    if dataset_url:
        if not dataset_url.startswith(("https://", "http://")):
            raise ValueError("DATASET_PARQUET_URL harus berupa URL HTTP(S).")

        cache_path = Path("/tmp/metrik_operasional_remote.parquet")
        if not cache_path.is_file():
            request = urllib.request.Request(
                dataset_url, headers={"User-Agent": "metrik-operasional-dashboard/1.0"}
            )
            with urllib.request.urlopen(request, timeout=120) as response:
                with cache_path.open("wb") as output:
                    shutil.copyfileobj(response, output)
        return cache_path

    return None


@st.cache_data(show_spinner="Memuat dataset Parquet...")
def load_data() -> pl.DataFrame:
    path = resolve_dataset_path()
    if path is not None:
        frame = pl.read_parquet(path)
    elif os.getenv("APP_ENV", "local").lower() == "production":
        raise FileNotFoundError(
            "Dataset belum dikonfigurasi. Tambahkan DATASET_PARQUET_URL "
            "pada Environment Variables layanan Render."
        )
    else:
        frame = generate_demo_data()
    return validate_and_clean(frame)


try:
    df = load_data()
except Exception as exc:
    st.error(f"Gagal memuat dataset: {exc}")
    st.stop()

if df.is_empty():
    st.error("Dataset kosong setelah validasi.")
    st.stop()

st.sidebar.header("🔍 Filter Analisis")
regions = sorted(df["wilayah"].drop_nulls().unique().to_list())
categories = sorted(df["kategori"].drop_nulls().unique().to_list())
selected_regions = st.sidebar.multiselect("Pilih wilayah", regions, default=regions)
selected_categories = st.sidebar.multiselect("Pilih kategori", categories, default=categories)

min_date = df["tanggal"].min()
max_date = df["tanggal"].max()
date_range = st.sidebar.slider(
    "Rentang tanggal",
    min_value=date(min_date.year, min_date.month, min_date.day),
    max_value=date(max_date.year, max_date.month, max_date.day),
    value=(date(min_date.year, min_date.month, min_date.day),
           date(max_date.year, max_date.month, max_date.day)),
)

filtered = df.filter(
    pl.col("wilayah").is_in(selected_regions)
    & pl.col("kategori").is_in(selected_categories)
    & pl.col("tanggal").is_between(date_range[0], date_range[1], closed="both")
)
total_rows = filtered.height
if total_rows == 0:
    st.warning("Tidak ada data yang cocok dengan kombinasi filter.")
    st.stop()

outliers = deteksi_anomali_iqr_polars(filtered)
mean_value = float(filtered["nilai_metrik"].mean() or 0)
max_value = float(filtered["nilai_metrik"].max() or 0)
min_value = float(filtered["nilai_metrik"].min() or 0)
outlier_count = int(outliers["is_outlier"].sum())

k1, k2, k3, k4 = st.columns(4)
k1.metric("Data Terfilter", f"{total_rows:,}".replace(",", "."))
k2.metric("Rata-rata Metrik", f"{mean_value:.2f}")
k3.metric("Nilai Maksimum", f"{max_value:.2f}")
k4.metric("Pencilan IQR", f"{outlier_count:,}".replace(",", "."))

tabs = st.tabs(["📈 Tren Temporal", "📊 Distribusi", "🏆 Ranking Wilayah", "💡 Insight", "📋 Data"])
pdf = filtered.to_pandas()

with tabs[0]:
    st.subheader("1. Tren harian dan rata-rata bergerak")
    daily = (
        filtered.group_by("tanggal")
        .agg(pl.col("nilai_metrik").mean().round(2).alias("rata_nilai"),
             pl.len().alias("volume"))
        .sort("tanggal")
    )
    daily = hitung_moving_average_polars(daily)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily["tanggal"], y=daily["rata_nilai"],
                             mode="lines", name="Nilai harian"))
    fig.add_trace(go.Scatter(x=daily["tanggal"], y=daily["ma_7d"],
                             mode="lines", name="Moving average 7 hari"))
    fig.update_layout(template="plotly_white", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

with tabs[1]:
    left, right = st.columns(2)
    with left:
        st.subheader("2. Box plot nilai per kategori dan wilayah")
        st.plotly_chart(px.box(pdf, x="kategori", y="nilai_metrik", color="wilayah",
                               template="plotly_white"), use_container_width=True)
    with right:
        st.subheader("3. Komposisi kategori")
        category_counts = pdf.groupby("kategori", as_index=False).size()
        st.plotly_chart(px.pie(category_counts, names="kategori", values="size",
                               hole=0.4, template="plotly_white"),
                        use_container_width=True)

    left, right = st.columns(2)
    with left:
        st.subheader("4. Histogram distribusi nilai")
        st.plotly_chart(px.histogram(pdf, x="nilai_metrik", color="kategori",
                                     nbins=30, template="plotly_white"),
                        use_container_width=True)
    with right:
        st.subheader("5. Heatmap rata-rata wilayah × kategori")
        heat = pdf.pivot_table(index="wilayah", columns="kategori",
                               values="nilai_metrik", aggfunc="mean")
        st.plotly_chart(px.imshow(heat, aspect="auto", text_auto=".2f",
                                  color_continuous_scale="Blues",
                                  template="plotly_white"),
                        use_container_width=True)

with tabs[2]:
    st.subheader("6. Ranking wilayah berdasarkan akumulasi metrik")
    ranking = (
        filtered.group_by("wilayah")
        .agg(pl.col("nilai_metrik").sum().round(2).alias("akumulasi_metrik"),
             pl.len().alias("jumlah_record"))
        .sort("akumulasi_metrik", descending=True)
    )
    st.plotly_chart(px.bar(ranking.to_pandas(), x="akumulasi_metrik", y="wilayah",
                           orientation="h", color="jumlah_record",
                           template="plotly_white"),
                    use_container_width=True)

with tabs[3]:
    st.subheader("Lima insight berdasarkan filter aktif")
    category_summary = (
        filtered.group_by("kategori")
        .agg(pl.len().alias("jumlah"), pl.col("nilai_metrik").mean().alias("rata"))
        .sort("jumlah", descending=True)
    )
    region_summary = (
        filtered.group_by("wilayah")
        .agg(pl.col("nilai_metrik").mean().alias("rata"),
             pl.len().alias("jumlah"))
    )
    daily_summary = (
        filtered.group_by("tanggal")
        .agg(pl.col("nilai_metrik").mean().alias("rata"))
        .sort("tanggal")
    )
    top_category = category_summary.row(0, named=True)
    top_region = region_summary.sort("rata", descending=True).row(0, named=True)
    low_region = region_summary.sort("rata").row(0, named=True)
    peak_day = daily_summary.sort("rata", descending=True).row(0, named=True)
    lowest_day = daily_summary.sort("rata").row(0, named=True)
    insights = [
        f"Kategori dengan jumlah catatan terbanyak adalah {top_category['kategori']} "
        f"({top_category['jumlah']:,} catatan).",
        f"Rata-rata metrik tertinggi terdapat di {top_region['wilayah']} "
        f"({top_region['rata']:.2f}).",
        f"Rata-rata metrik terendah terdapat di {low_region['wilayah']} "
        f"({low_region['rata']:.2f}).",
        f"Hari dengan rata-rata tertinggi adalah {peak_day['tanggal']} "
        f"({peak_day['rata']:.2f}).",
        f"Hari dengan rata-rata terendah adalah {lowest_day['tanggal']} "
        f"({lowest_day['rata']:.2f}).",
    ]
    for number, insight in enumerate(insights, start=1):
        st.markdown(f"{number}. {insight}")
    st.caption("Insight dihitung ulang dari data yang sedang terfilter; bukan kesimpulan kausal.")

    if "is_anomaly" in df.columns and df["is_anomaly"].n_unique() > 1:
        st.divider()
        st.subheader("Evaluasi model deteksi anomali — Isolation Forest")
        st.caption("Evaluasi menggunakan sampel berlabel sintetis; label hanya menjadi target, bukan fitur.")
        try:
            model_metrics = evaluate_anomaly_model(df, sample_size=30_000)
            m1, m2, m3 = st.columns(3)
            m1.metric("Precision", f"{model_metrics['precision']:.3f}")
            m2.metric("Recall", f"{model_metrics['recall']:.3f}")
            m3.metric("F1-score", f"{model_metrics['f1']:.3f}")
            st.caption(
                f"Sampel {model_metrics['sample_rows']:,} baris; "
                f"train {model_metrics['train_rows']:,}; test {model_metrics['test_rows']:,}."
            )
        except ValueError as exc:
            st.warning(f"Evaluasi model belum tersedia: {exc}")

with tabs[4]:
    st.subheader("Cuplikan data tervalidasi")
    st.dataframe(outliers.head(500).to_pandas(), use_container_width=True, hide_index=True)
    st.download_button(
        "Unduh data terfilter (CSV)",
        data=filtered.head(100_000).write_csv(),
        file_name="metrik_operasional_terfilter.csv",
        mime="text/csv",
    )
