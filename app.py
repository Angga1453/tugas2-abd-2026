from datetime import date

import duckdb
import polars as pl
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_pipeline import generate_demo_data
from src.queries import (
    deteksi_anomali_iqr_polars,
    hitung_moving_average_polars,
    query_distribusi_kategori,
)


st.set_page_config(
    page_title="Dashboard Pemantauan Metrik Operasional",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("📊 Dashboard Pemantauan Metrik Operasional Indonesia")
st.caption("Produk data interaktif — Tugas 2 Analisis Big Data")


@st.cache_data(show_spinner="Memuat dan mengagregasi 1,2 juta baris data...")
def load_data() -> pl.DataFrame:
    return generate_demo_data()


df = load_data()

st.sidebar.header("🔍 Filter Analisis")

daftar_wilayah = sorted(df["wilayah"].unique().to_list())
wilayah_terpilih = st.sidebar.multiselect(
    "Pilih wilayah",
    options=daftar_wilayah,
    default=daftar_wilayah,
)

daftar_kategori = sorted(df["kategori"].unique().to_list())
kategori_terpilih = st.sidebar.multiselect(
    "Pilih kategori",
    options=daftar_kategori,
    default=daftar_kategori,
)

tanggal_min = df["tanggal"].min()
tanggal_max = df["tanggal"].max()
rentang_tanggal = st.sidebar.slider(
    "Rentang tanggal",
    min_value=date(tanggal_min.year, tanggal_min.month, tanggal_min.day),
    max_value=date(tanggal_max.year, tanggal_max.month, tanggal_max.day),
    value=(
        date(tanggal_min.year, tanggal_min.month, tanggal_min.day),
        date(tanggal_max.year, tanggal_max.month, tanggal_max.day),
    ),
)

df_terfilter = df.filter(
    pl.col("wilayah").is_in(wilayah_terpilih)
    & pl.col("kategori").is_in(kategori_terpilih)
    & pl.col("tanggal").is_between(
        rentang_tanggal[0],
        rentang_tanggal[1],
        closed="both",
    )
)

df_anomali = deteksi_anomali_iqr_polars(df_terfilter)
total_baris = df_terfilter.height
rata_metrik = df_terfilter["nilai_metrik"].mean() if total_baris else 0.0
maks_metrik = df_terfilter["nilai_metrik"].max() if total_baris else 0.0
jumlah_anomali = (
    int(df_anomali["is_outlier"].sum()) if "is_outlier" in df_anomali.columns else 0
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Data Terfilter", f"{total_baris:,}".replace(",", "."))
col2.metric("Rata-rata Metrik", f"{rata_metrik:.2f}")
col3.metric("Nilai Maksimum", f"{maks_metrik:.2f}")
col4.metric("Pencilan IQR", f"{jumlah_anomali:,}".replace(",", "."))

if total_baris == 0:
    st.warning("Tidak ada data yang cocok dengan kombinasi filter.")
    st.stop()

tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Tren Temporal",
    "📊 Distribusi",
    "🏆 Ranking Wilayah",
    "📋 Tabel & Unduh",
])

with tab1:
    st.subheader("Tren Harian dan Rata-rata Bergerak")
    df_tren = (
        df_terfilter.group_by("tanggal")
        .agg(
            pl.col("nilai_metrik").mean().round(2).alias("rata_nilai"),
            pl.len().alias("volume"),
        )
        .sort("tanggal")
    )
    df_tren = hitung_moving_average_polars(df_tren)

    fig_tren = go.Figure()
    fig_tren.add_trace(go.Scatter(
        x=df_tren["tanggal"],
        y=df_tren["rata_nilai"],
        mode="lines",
        name="Nilai Harian",
        line={"color": "#93c5fd", "width": 1},
    ))
    fig_tren.add_trace(go.Scatter(
        x=df_tren["tanggal"],
        y=df_tren["ma_7d"],
        mode="lines",
        name="MA 7 Hari",
        line={"color": "#1d4ed8", "width": 2.5},
    ))
    fig_tren.update_layout(
        template="plotly_white",
        hovermode="x unified",
        xaxis={"rangeslider": {"visible": True}},
    )
    st.plotly_chart(fig_tren, use_container_width=True)

with tab2:
    left, right = st.columns(2)
    with left:
        st.subheader("Sebaran Nilai")
        fig_box = px.box(
            df_terfilter.to_pandas(),
            x="kategori",
            y="nilai_metrik",
            color="wilayah",
            template="plotly_white",
        )
        st.plotly_chart(fig_box, use_container_width=True)
    with right:
        st.subheader("Komposisi Kategori")
        con = duckdb.connect()
        con.register("transaksi", df_terfilter)
        df_kategori = query_distribusi_kategori(con, "transaksi")
        con.close()
        fig_pie = px.pie(
            df_kategori.to_pandas(),
            names="kategori",
            values="jumlah_item",
            hole=0.45,
            template="plotly_white",
        )
        st.plotly_chart(fig_pie, use_container_width=True)

with tab3:
    st.subheader("10 Wilayah Teratas Berdasarkan Akumulasi Metrik")
    df_ranking = (
        df_terfilter.group_by("wilayah")
        .agg(
            pl.col("nilai_metrik").sum().round(2).alias("akumulasi_metrik"),
            pl.len().alias("jumlah_record"),
        )
        .sort("akumulasi_metrik", descending=True)
        .head(10)
    )
    fig_ranking = px.bar(
        df_ranking.to_pandas(),
        x="akumulasi_metrik",
        y="wilayah",
        orientation="h",
        color="jumlah_record",
        template="plotly_white",
    )
    fig_ranking.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_ranking, use_container_width=True)

with tab4:
    st.subheader("Cuplikan Data Terstruktur")
    st.dataframe(
        df_anomali.head(500).to_pandas(),
        use_container_width=True,
        hide_index=True,
    )
    st.download_button(
        "Unduh data terfilter (CSV)",
        data=df_terfilter.head(100_000).write_csv(),
        file_name="metrik_operasional_terfilter.csv",
        mime="text/csv",
    )
