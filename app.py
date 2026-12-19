from __future__ import annotations

from datetime import date
from pathlib import Path
import os
import urllib.request

import polars as pl
import plotly.graph_objects as go
import streamlit as st

from src.data_pipeline import generate_demo_data
from src.model import evaluate_anomaly_model
from src.quality import validate_and_clean

st.set_page_config(
    page_title="Operational Metrics | Analytics",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------
# Visual system
# ---------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
    :root { --ink:#172B4D; --muted:#66758A; --line:#E5EAF1; --paper:#F5F7FA; --navy:#132B45; --teal:#168C86; }
    html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
    .stApp { background:var(--paper); }
    [data-testid="stHeader"] { background:rgba(245,247,250,.92); }
    .block-container { padding-top:1.7rem; padding-bottom:3rem; max-width:1440px; }
    h1,h2,h3 { font-family:'Manrope',sans-serif !important; color:var(--ink); letter-spacing:-.035em; }
    h1 { font-size:2.05rem !important; font-weight:800 !important; }
    h2 { font-size:1.35rem !important; font-weight:750 !important; }
    h3 { font-size:1.02rem !important; font-weight:700 !important; }
    p, label, span { color:var(--ink); }
    [data-testid="stSidebar"] { background:#10283F; }
    [data-testid="stSidebar"] * { color:#EAF1F7 !important; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#B9C8D8 !important; }
    [data-testid="stMetric"] { background:#FFFFFF; border:1px solid var(--line); padding:17px 19px; border-radius:13px; box-shadow:0 2px 8px rgba(22,43,69,.035); }
    [data-testid="stMetricLabel"] { color:#66758A !important; font-size:.82rem; font-weight:600; }
    [data-testid="stMetricValue"] { color:#172B4D !important; font-family:'Manrope',sans-serif; font-weight:800; }
    [data-testid="stTabs"] button { font-weight:650; }
    [data-testid="stTabs"] button[aria-selected="true"] { color:#137E79; border-bottom-color:#137E79; }
    [data-testid="stPlotlyChart"] { background:#fff; border:1px solid var(--line); border-radius:13px; padding:8px; }
    [data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
    .hero { background:linear-gradient(115deg,#10283F 0%,#1A4961 68%,#167E7B 100%); padding:28px 32px; border-radius:18px; color:white; margin-bottom:22px; }
    .hero-kicker { color:#A9D8D5; font-size:.72rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; margin-bottom:8px; }
    .hero-title { color:white; font-family:'Manrope',sans-serif; font-size:1.8rem; line-height:1.2; font-weight:800; margin:0; }
    .hero-sub { color:#D0E0E9; font-size:.92rem; margin-top:9px; max-width:780px; }
    .section-note { color:#66758A; font-size:.86rem; margin-top:-7px; margin-bottom:14px; }
    .insight-card { background:#fff; border:1px solid var(--line); border-left:4px solid #168C86; border-radius:12px; padding:15px 18px; margin:9px 0; }
    .insight-label { color:#168C86; font-size:.72rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; }
    .insight-text { color:#243B53; font-size:.94rem; margin-top:5px; line-height:1.5; }
    .small-muted { color:#758397; font-size:.78rem; }
    div[data-testid="stAlert"] { border-radius:11px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------
def resolve_dataset_path() -> Path | None:
    local_path = Path(os.getenv("DATASET_PARQUET_PATH", "data/processed/metrik_operasional.parquet"))
    if local_path.is_file():
        return local_path

    dataset_url = os.getenv("DATASET_PARQUET_URL", "").strip()
    if not dataset_url:
        return None
    if not dataset_url.startswith("https://"):
        raise ValueError("DATASET_PARQUET_URL harus menggunakan HTTPS.")

    cache_path = Path("/tmp/metrik_operasional_remote.parquet")
    if not cache_path.is_file() or cache_path.stat().st_size == 0:
        request = urllib.request.Request(
            dataset_url,
            headers={"User-Agent": "operational-metrics-dashboard/2.0"},
        )
        with urllib.request.urlopen(request, timeout=180) as response:
            content_type = response.headers.get("Content-Type", "")
            if "text/html" in content_type.lower():
                raise ValueError("URL dataset mengembalikan halaman HTML, bukan file Parquet.")
            temporary_path = cache_path.with_suffix(".download")
            with temporary_path.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    output.write(chunk)
            if temporary_path.stat().st_size < 100:
                temporary_path.unlink(missing_ok=True)
                raise ValueError("File Parquet yang diunduh kosong atau tidak lengkap.")
            temporary_path.replace(cache_path)
    return cache_path


@st.cache_data(show_spinner="Memuat dan memvalidasi dataset…")
def load_data() -> tuple[pl.DataFrame, str]:
    path = resolve_dataset_path()
    if path is None:
        if os.getenv("APP_ENV", "local").lower() == "production":
            raise FileNotFoundError("DATASET_PARQUET_URL belum diatur pada Environment Variables Render.")
        frame = generate_demo_data()
        source = "Generator data sintetis lokal"
    else:
        frame = pl.read_parquet(path)
        source = "Hugging Face · Parquet"
    cleaned = validate_and_clean(frame)
    if cleaned.is_empty():
        raise ValueError("Dataset tidak memiliki baris valid setelah proses validasi.")
    return cleaned, source


try:
    df, data_source = load_data()
except Exception as exc:
    st.error(f"Dataset gagal dimuat: {exc}")
    st.stop()

# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def fmt_int(value: int | float) -> str:
    return f"{value:,.0f}".replace(",", ".")


def fmt_num(value: float | int | None, digits: int = 2) -> str:
    if value is None:
        return "—"
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def chart_layout(title: str = "") -> dict:
    return {
        "title": {"text": title, "font": {"size": 15, "color": "#243B53"}},
        "template": "plotly_white",
        "font": {"family": "DM Sans, sans-serif", "color": "#42566D"},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "margin": {"l": 45, "r": 20, "t": 55, "b": 45},
        "hoverlabel": {"bgcolor": "#10283F", "font": {"color": "white"}},
        "legend": {"orientation": "h", "y": 1.12, "x": 0},
    }


def empty_chart_message(message: str) -> None:
    st.info(message)


def as_dates(frame: pl.DataFrame) -> list:
    return frame["tanggal"].to_list()


# ---------------------------------------------------------------------
# Header and global filters
# ---------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
      <div class="hero-kicker">Data intelligence · Operational performance</div>
      <p class="hero-title">Pemantauan Metrik Operasional</p>
      <div class="hero-sub">Ringkasan performa, pola temporal, distribusi, dan anomali berdasarkan data yang dipilih. Gunakan filter untuk mengubah seluruh analisis secara konsisten.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("## Ruang Analisis")
    st.caption("Filter diterapkan ke seluruh tab.")
    regions = sorted(df["wilayah"].drop_nulls().unique().to_list())
    categories = sorted(df["kategori"].drop_nulls().unique().to_list())
    selected_regions = st.multiselect("Wilayah", regions, default=regions)
    selected_categories = st.multiselect("Kategori", categories, default=categories)

    min_date = df["tanggal"].min()
    max_date = df["tanggal"].max()
    date_values = st.date_input(
        "Periode analisis",
        value=(date(min_date.year, min_date.month, min_date.day), date(max_date.year, max_date.month, max_date.day)),
        min_value=date(min_date.year, min_date.month, min_date.day),
        max_value=date(max_date.year, max_date.month, max_date.day),
        format="DD/MM/YYYY",
    )
    if isinstance(date_values, (tuple, list)) and len(date_values) == 2:
        start_date, end_date = date_values
    elif isinstance(date_values, (tuple, list)) and len(date_values) == 1:
        start_date = end_date = date_values[0]
    else:
        start_date = end_date = date_values

    st.divider()
    st.markdown("**Sumber data**")
    st.caption(data_source)
    st.caption(f"{fmt_int(df.height)} baris tervalidasi")
    if st.button("Muat ulang dataset", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

if not selected_regions or not selected_categories:
    st.warning("Pilih minimal satu wilayah dan satu kategori pada panel filter.")
    st.stop()

filtered = df.filter(
    pl.col("wilayah").is_in(selected_regions)
    & pl.col("kategori").is_in(selected_categories)
    & pl.col("tanggal").is_between(start_date, end_date, closed="both")
).sort("tanggal")

if filtered.is_empty():
    st.warning("Tidak ada data pada kombinasi filter dan periode tersebut. Perluas rentang tanggal atau pilih kategori/wilayah lain.")
    st.stop()

total_rows = filtered.height
mean_value = float(filtered["nilai_metrik"].mean() or 0.0)
median_value = float(filtered["nilai_metrik"].median() or 0.0)
max_value = float(filtered["nilai_metrik"].max() or 0.0)
min_value = float(filtered["nilai_metrik"].min() or 0.0)
q1 = float(filtered["nilai_metrik"].quantile(0.25) or 0.0)
q3 = float(filtered["nilai_metrik"].quantile(0.75) or 0.0)
iqr = q3 - q1
lower_bound = q1 - 1.5 * iqr
upper_bound = q3 + 1.5 * iqr
outliers = filtered.with_columns(
    ((pl.col("nilai_metrik") < lower_bound) | (pl.col("nilai_metrik") > upper_bound)).alias("is_outlier")
)
outlier_count = int(outliers["is_outlier"].sum())
anomaly_count = int(filtered["is_anomaly"].cast(pl.Int8).sum()) if "is_anomaly" in filtered.columns else 0
period_days = (end_date - start_date).days + 1

st.markdown("### Ikhtisar kinerja")
st.markdown(
    f'<div class="section-note">Periode {start_date.strftime("%d %b %Y")} – {end_date.strftime("%d %b %Y")} · {len(selected_regions)} wilayah · {len(selected_categories)} kategori</div>',
    unsafe_allow_html=True,
)
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total observasi", fmt_int(total_rows))
k2.metric("Rata-rata metrik", fmt_num(mean_value))
k3.metric("Median metrik", fmt_num(median_value))
k4.metric("Rentang nilai", f"{fmt_num(min_value)} – {fmt_num(max_value)}")
k5.metric("Pencilan IQR", f"{fmt_int(outlier_count)} ({outlier_count / total_rows:.1%})")

tabs = st.tabs(["Ikhtisar temporal", "Distribusi", "Perbandingan wilayah", "Insight & model", "Eksplorasi data"])

# ---------------------------------------------------------------------
# 1. Temporal analysis
# ---------------------------------------------------------------------
with tabs[0]:
    st.markdown("### Pergerakan metrik dari waktu ke waktu")
    st.markdown('<div class="section-note">Garis utama menunjukkan rata-rata nilai pada setiap tanggal. Garis putus-putus adalah rata-rata bergerak 7 observasi harian, untuk membantu membaca arah tren dan meredam fluktuasi jangka pendek.</div>', unsafe_allow_html=True)

    daily = (
        filtered.group_by("tanggal")
        .agg(
            pl.col("nilai_metrik").mean().alias("rata_harian"),
            pl.col("nilai_metrik").sum().alias("total_harian"),
            pl.len().alias("volume"),
        )
        .sort("tanggal")
        .with_columns(pl.col("rata_harian").rolling_mean(window_size=7, min_samples=1).alias("rata_bergerak_7"))
    )
    if daily.height:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=as_dates(daily), y=daily["rata_harian"].to_list(), name="Rata-rata harian",
            mode="lines", line={"color": "#168C86", "width": 2.4},
            hovertemplate="%{x|%d %b %Y}<br>Rata-rata: %{y:.2f}<extra></extra>",
        ))
        fig.add_trace(go.Scatter(
            x=as_dates(daily), y=daily["rata_bergerak_7"].to_list(), name="Rata-rata bergerak 7 hari",
            mode="lines", line={"color": "#E09B45", "width": 2.5, "dash": "dash"},
            hovertemplate="%{x|%d %b %Y}<br>MA 7 hari: %{y:.2f}<extra></extra>",
        ))
        fig.update_layout(**chart_layout(), hovermode="x unified", xaxis_title="Tanggal", yaxis_title="Nilai metrik")
        st.plotly_chart(fig, use_container_width=True)

        v1, v2, v3 = st.columns(3)
        v1.metric("Hari teramati", fmt_int(daily.height))
        v2.metric("Rata-rata volume harian", fmt_num(float(daily["volume"].mean()), 1))
        v3.metric("Total akumulasi metrik", fmt_num(float(daily["total_harian"].sum()), 2))
        with st.expander("Lihat tabel ringkasan harian"):
            st.dataframe(daily.head(500), use_container_width=True, hide_index=True)
    else:
        empty_chart_message("Tidak ada observasi untuk ditampilkan pada periode ini.")

# ---------------------------------------------------------------------
# 2. Distribution analysis
# ---------------------------------------------------------------------
with tabs[1]:
    st.markdown("### Bentuk dan komposisi data")
    st.markdown('<div class="section-note">Distribusi memperlihatkan sebaran nilai, perbedaan antar kategori, serta kontribusi masing-masing kelompok terhadap seluruh observasi terpilih.</div>', unsafe_allow_html=True)

    category_summary = (
        filtered.group_by("kategori")
        .agg(
            pl.len().alias("jumlah_observasi"),
            pl.col("nilai_metrik").mean().alias("rata_rata"),
            pl.col("nilai_metrik").median().alias("median"),
            pl.col("nilai_metrik").min().alias("minimum"),
            pl.col("nilai_metrik").max().alias("maksimum"),
        )
        .sort("jumlah_observasi", descending=True)
    )
    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure(go.Pie(
            labels=category_summary["kategori"].to_list(),
            values=category_summary["jumlah_observasi"].to_list(),
            hole=.62,
            textinfo="label+percent",
            marker={"colors": ["#168C86", "#E09B45", "#4776A8", "#9A83C7", "#D16D62"]},
            hovertemplate="%{label}<br>%{value:,} observasi<br>%{percent}<extra></extra>",
        ))
        fig.update_layout(**chart_layout("Kontribusi observasi per kategori"), showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = go.Figure()
        for category in category_summary["kategori"].to_list():
            category_values = filtered.filter(pl.col("kategori") == category)["nilai_metrik"]
            values = category_values.sample(n=min(10_000, category_values.len()), seed=42).to_list()
            fig.add_trace(go.Box(y=values, name=category, boxpoints=False))
        fig.update_layout(**chart_layout("Sebaran nilai menurut kategori"), yaxis_title="Nilai metrik", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        fig = go.Figure()
        fig.add_trace(go.Histogram(
            x=filtered["nilai_metrik"].sample(n=min(50_000, total_rows), seed=42).to_list(), nbinsx=30,
            marker={"color": "#4776A8", "line": {"color": "#FFFFFF", "width": .5}},
            hovertemplate="Rentang nilai: %{x}<br>Frekuensi: %{y}<extra></extra>",
        ))
        fig.update_layout(**chart_layout("Frekuensi nilai metrik"), xaxis_title="Nilai metrik", yaxis_title="Jumlah observasi")
        st.plotly_chart(fig, use_container_width=True)
    with c4:
        region_category = (
            filtered.group_by(["wilayah", "kategori"])
            .agg(pl.col("nilai_metrik").mean().alias("rata_rata"))
        )
        heat_regions = sorted(region_category["wilayah"].unique().to_list())
        heat_categories = category_summary["kategori"].to_list()
        z = []
        for region in heat_regions:
            row = []
            for category in heat_categories:
                match = region_category.filter((pl.col("wilayah") == region) & (pl.col("kategori") == category))
                row.append(float(match["rata_rata"][0]) if match.height else None)
            z.append(row)
        fig = go.Figure(go.Heatmap(
            z=z, x=heat_categories, y=heat_regions, colorscale="Teal",
            colorbar={"title": "Rata-rata"}, hovertemplate="Wilayah: %{y}<br>Kategori: %{x}<br>Rata-rata: %{z:.2f}<extra></extra>",
        ))
        fig.update_layout(**chart_layout("Rata-rata metrik · wilayah × kategori"), xaxis_title="Kategori", yaxis_title="Wilayah")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Ringkasan kategori")
    st.dataframe(category_summary, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------
# 3. Regional comparison
# ---------------------------------------------------------------------
with tabs[2]:
    st.markdown("### Kinerja relatif antarwilayah")
    st.markdown('<div class="section-note">Peringkat disajikan berdasarkan metrik yang dipilih. Total akumulasi dipengaruhi oleh jumlah observasi; rata-rata lebih tepat untuk membandingkan tingkat nilai antarwilayah.</div>', unsafe_allow_html=True)
    ranking_metric = st.radio(
        "Dasar pemeringkatan",
        ["Rata-rata metrik", "Total akumulasi", "Jumlah observasi"],
        horizontal=True,
    )
    ranking = (
        filtered.group_by("wilayah")
        .agg(
            pl.len().alias("jumlah_observasi"),
            pl.col("nilai_metrik").mean().alias("rata_rata"),
            pl.col("nilai_metrik").sum().alias("total_akumulasi"),
            pl.col("nilai_metrik").median().alias("median"),
        )
    )
    metric_map = {
        "Rata-rata metrik": "rata_rata",
        "Total akumulasi": "total_akumulasi",
        "Jumlah observasi": "jumlah_observasi",
    }
    sort_column = metric_map[ranking_metric]
    ranking = ranking.sort(sort_column, descending=True)
    fig = go.Figure(go.Bar(
        x=ranking[sort_column].to_list(),
        y=ranking["wilayah"].to_list(),
        orientation="h",
        marker={"color": ranking[sort_column].to_list(), "colorscale": [[0, "#B8D8D5"], [1, "#147D78"]]},
        text=[fmt_num(v, 2) if sort_column != "jumlah_observasi" else fmt_int(v) for v in ranking[sort_column].to_list()],
        textposition="outside",
        hovertemplate="Wilayah: %{y}<br>Nilai: %{x:,.2f}<extra></extra>",
    ))
    fig.update_layout(**chart_layout(f"Peringkat berdasarkan {ranking_metric.lower()}"), yaxis={"autorange": "reversed"}, xaxis_title=ranking_metric, yaxis_title="")
    st.plotly_chart(fig, use_container_width=True)

    r1, r2, r3 = st.columns(3)
    top = ranking.row(0, named=True)
    bottom = ranking.row(ranking.height - 1, named=True)
    r1.metric("Peringkat tertinggi", str(top["wilayah"]))
    r2.metric("Peringkat terendah", str(bottom["wilayah"]))
    r3.metric("Jumlah wilayah", fmt_int(ranking.height))
    st.dataframe(ranking.with_columns(
        pl.col("rata_rata").round(2),
        pl.col("total_akumulasi").round(2),
    ), use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------
# 4. Insights and model
# ---------------------------------------------------------------------
with tabs[3]:
    st.markdown("### Temuan utama pada data terpilih")
    st.markdown('<div class="section-note">Insight dihitung ulang mengikuti filter aktif. Temuan bersifat deskriptif dan tidak menyatakan hubungan sebab-akibat.</div>', unsafe_allow_html=True)

    cat = (
        filtered.group_by("kategori")
        .agg(pl.len().alias("n"), pl.col("nilai_metrik").mean().alias("mean"))
        .sort("n", descending=True)
    )
    reg = (
        filtered.group_by("wilayah")
        .agg(pl.len().alias("n"), pl.col("nilai_metrik").mean().alias("mean"))
        .sort("mean", descending=True)
    )
    daily_insight = (
        filtered.group_by("tanggal")
        .agg(pl.col("nilai_metrik").mean().alias("mean"))
        .sort("tanggal")
    )
    peak = daily_insight.sort("mean", descending=True).row(0, named=True)
    trough = daily_insight.sort("mean").row(0, named=True)
    top_cat = cat.row(0, named=True)
    top_reg = reg.row(0, named=True)
    low_reg = reg.row(reg.height - 1, named=True)
    share = top_cat["n"] / total_rows * 100
    change = None
    if daily_insight.height >= 2:
        window = min(7, max(1, daily_insight.height // 2))
        first_mean = float(daily_insight.head(window)["mean"].mean())
        last_mean = float(daily_insight.tail(window)["mean"].mean())
        if first_mean:
            change = (last_mean - first_mean) / abs(first_mean) * 100

    insight_items = [
        ("Komposisi terbesar", f"{top_cat['kategori']} menyumbang {fmt_num(share, 1)}% observasi ({fmt_int(top_cat['n'])} baris), menjadikannya kategori dengan frekuensi tertinggi."),
        ("Rata-rata wilayah tertinggi", f"{top_reg['wilayah']} mencatat rata-rata {fmt_num(top_reg['mean'])} dari {fmt_int(top_reg['n'])} observasi."),
        ("Rata-rata wilayah terendah", f"{low_reg['wilayah']} mencatat rata-rata {fmt_num(low_reg['mean'])}. Perbedaan ini bersifat deskriptif dan perlu dibaca bersama jumlah observasi."),
        ("Puncak periode", f"Rata-rata harian tertinggi terjadi pada {peak['tanggal'].strftime('%d %b %Y')} sebesar {fmt_num(peak['mean'])}."),
        ("Titik terendah", f"Rata-rata harian terendah terjadi pada {trough['tanggal'].strftime('%d %b %Y')} sebesar {fmt_num(trough['mean'])}."),
    ]
    if change is not None:
        direction = "meningkat" if change > 0 else "menurun" if change < 0 else "relatif tetap"
        insight_items.append(("Perubahan awal ke akhir", f"Rata-rata pada bagian akhir periode {direction} {fmt_num(abs(change), 1)}% dibanding bagian awal, menggunakan jendela {window} hari."))
    for label, body in insight_items:
        st.markdown(
            f'<div class="insight-card"><div class="insight-label">{label}</div><div class="insight-text">{body}</div></div>',
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown("### Deteksi anomali")
    st.markdown('<div class="section-note">IQR menandai nilai yang berada di luar batas kuartil. Label anomali sintetis pada dataset merupakan ground truth buatan untuk demonstrasi evaluasi model, bukan label dari kejadian nyata.</div>', unsafe_allow_html=True)
    a1, a2, a3 = st.columns(3)
    a1.metric("Batas bawah IQR", fmt_num(lower_bound))
    a2.metric("Batas atas IQR", fmt_num(upper_bound))
    a3.metric("Observasi di luar batas", f"{fmt_int(outlier_count)} ({outlier_count / total_rows:.2%})")
    with st.expander("Evaluasi Isolation Forest"):
        if "is_anomaly" in df.columns and df["is_anomaly"].n_unique() > 1:
            try:
                with st.spinner("Melatih dan mengevaluasi model pada sampel…"):
                    metrics = evaluate_anomaly_model(df, sample_size=30_000)
                m1, m2, m3 = st.columns(3)
                m1.metric("Precision", f"{metrics['precision']:.3f}")
                m2.metric("Recall", f"{metrics['recall']:.3f}")
                m3.metric("F1-score", f"{metrics['f1']:.3f}")
                st.caption(
                    f"Sampel {fmt_int(metrics['sample_rows'])} baris · "
                    f"Data latih {fmt_int(metrics['train_rows'])} · "
                    f"Data uji {fmt_int(metrics['test_rows'])}. "
                    "Hasil dipengaruhi oleh karakteristik label sintetis."
                )
            except Exception as exc:
                st.warning(f"Evaluasi model belum dapat dilakukan: {exc}")
        else:
            st.info("Kolom label anomali tidak tersedia atau hanya memiliki satu kelas.")

# ---------------------------------------------------------------------
# 5. Data exploration
# ---------------------------------------------------------------------
with tabs[4]:
    st.markdown("### Eksplorasi observasi")
    st.markdown('<div class="section-note">Telusuri sampel data sesuai filter, tampilkan penanda pencilan, dan unduh hasil terfilter. Tabel dibatasi per halaman agar aplikasi tetap responsif.</div>', unsafe_allow_html=True)
    data_view = outliers.sort("tanggal", descending=True)
    page_size = st.selectbox("Baris per halaman", [25, 50, 100, 250], index=1)
    total_pages = max(1, (data_view.height + page_size - 1) // page_size)
    page = st.number_input("Halaman", min_value=1, max_value=total_pages, value=1, step=1)
    start = (int(page) - 1) * page_size
    page_data = data_view.slice(start, page_size)
    st.caption(f"Menampilkan {fmt_int(start + 1)}–{fmt_int(min(start + page_size, data_view.height))} dari {fmt_int(data_view.height)} observasi.")
    st.dataframe(page_data, use_container_width=True, hide_index=True, height=430)

    download_limit = min(total_rows, 100_000)
    csv_data = filtered.head(download_limit).write_csv()
    st.download_button(
        f"Unduh CSV ({fmt_int(download_limit)} baris pertama)",
        data=csv_data,
        file_name="metrik_operasional_terfilter.csv",
        mime="text/csv",
        use_container_width=False,
    )
    if total_rows > download_limit:
        st.caption("Unduhan dibatasi 100.000 baris per permintaan untuk menjaga penggunaan memori.")

st.markdown("---")
st.markdown(
    f'<div class="small-muted">Operational Metrics Analytics · {fmt_int(df.height)} baris tervalidasi · Sumber: {data_source}. Dataset bersifat sintetis untuk kebutuhan demonstrasi analitik.</div>',
    unsafe_allow_html=True,
)
