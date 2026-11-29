# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data  
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)  
**Nama Tim:** Data Insight Indonesia  
**Topik / Judul Produk Data:** Dashboard Pemantauan Metrik Operasional Indonesia  

---

## 1. Problem Statement & Sasaran Pengguna (The Pitch)

### 1.1 Latar Belakang Masalah
Organisasi perlu memantau volume aktivitas dan tingkat metrik operasional lintas wilayah secara cepat. Data sintetis berukuran besar digunakan untuk mensimulasikan ribuan pencatatan harian, sehingga pengambilan keputusan dapat diuji melalui filter, agregasi temporal, ranking wilayah, dan deteksi pencilan.

### 1.2 Target Pengguna (Target Audience)
Pengguna utama adalah analis operasional, pengelola layanan, pemangku kebijakan daerah, dan mahasiswa yang mempelajari teknik analitik big data.

### 1.3 Nilai Tambah & Wawasan Utama
Pengguna dapat membandingkan performa wilayah, menemukan tren dan pola musiman, mengidentifikasi kategori dominan, serta mendeteksi nilai pencilan yang memerlukan investigasi lanjutan.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | Synthetic Indonesian Operational Metrics |
| **Sumber Resmi** | Dataset demonstrasi sintesis yang dibangkitkan oleh aplikasi |
| **Format Awal** | Parquet (opsional) / tabel in-memory |
| **Ukuran Data** | 1.200.000 baris |
| **Dimensi Waktu / Temporal** | 2024-01-01 s.d. 2026-12-31, harian |
| **Fitur / Kolom Kunci** | `tanggal`, `wilayah`, `kategori`, `nilai_metrik` |

---

## 3. Diagram Arsitektur Data & Aliran Informasi

Gambarkan alur bagaimana data mengalir dari disk mentah hingga ke antarmuka pengguna:

```mermaid
flowchart TD
    A[Dataset Sintesis/Parquet >1M Baris] --> B[DuckDB In-Process Analytics Engine]
    B -->|Filter & Agregasi Cepat| C[Polars LazyFrame Transformation]
    C -->|Hasil Ringkas Terstruktur| D[Streamlit Caching Layer @st.cache_data]
    D --> E[Interactive UI Controls: Sidebar Widgets & Date Pickers]
    E --> F[Plotly Express / Altair Charts]
    F --> G[HuggingFace Spaces Live Web App]
```

---

## 4. Rencana Pemrosesan Data & Strategi Caching

### 4.1 Peran DuckDB (SQL Engine)
- Pada versi demonstrasi, dataset dibangkitkan melalui kueri DuckDB in-process dengan rentang satu sampai 1.200.000 baris.
- Pada deployment data produksi, dataset dapat dibaca langsung melalui `read_parquet('data/raw/*.parquet')` atau `read_csv_auto(...)`.
- DuckDB menangani pembangkitan dan agregasi SQL dasar; kueri distribusi kategori menggunakan `WITH`, `COUNT`, dan perhitungan persentase.
- Kueri dapat diperluas dengan `SUMMARIZE`, agregasi bulanan, ranking `ROW_NUMBER()`, dan window function untuk running total.

### 4.2 Peran Polars (Transformasi Data)
- Polars menyimpan hasil terstruktur sebagai DataFrame berjenis, melakukan agregasi temporal, rolling mean 7 hari, filter sidebar, dan deteksi outlier IQR.
- Transformasi dilakukan setelah agregasi agar data yang dikirim ke dashboard tetap ringkas.
- Modul `src/queries.py` memusatkan transformasi reusable agar UI tidak berisi SQL atau logika analitik berulang.

### 4.3 Strategi Optimasi Memori & Caching Streamlit
- Fungsi pembangkitan data diberi `@st.cache_data`, sehingga pemrosesan awal hanya dijalankan sekali per proses aplikasi.
- Filter wilayah, kategori, dan tanggal tetap mengoperasikan DataFrame terfilter, bukan mengunduh ulang data mentah.
- Data mentah produksi sebaiknya disimpan sebagai Parquet terpartisi dan dibaca parsial; jangan memuat seluruh file besar ke session state.
- Pilihan aggregate-on-demand dan cache kueri berat digunakan untuk menjaga penggunaan memori pada deployment gratis.

---

## 5. Rencana Tampilan Dashboard (Wireframe & Fitur UI)

1. **Header & Key Metrics KPI:**
   - 4 Kartu metrik ringkasan (Total data, rata-rata, rekor ekstrem, tren persentase).
2. **Filter Interaktif (Sidebar):**
   - Pemilihan stasiun/wilayah, slider rentang tanggal, filter kategori.
3. **Panel Visualisasi Utama:**
   - **Tab 1 — Tren Temporal:** Line chart interaktif dengan range slider dan moving average.
   - **Tab 2 — Analisis Distribusi & Anomali:** Box plot dan deteksi pencilan.
   - **Tab 3 — Peta Wilayah / Spasial:** Choropleth map sebaran provinsi atau scatter map koordinat stasiun.
   - **Tab 4 — Tabel Data Detail:** Tampilan cuplikan data terfilter dengan opsi download ringkasan CSV.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

| Anggota Tim | Tanggung Jawab Utama di Phase 1 - 4 |
|-------------|-------------------------------------|
| Angga Dwi Prasetyo | Desain arsitektur, data pipeline, dan integrasi Dockerfile |
| Dino Alfian Zamri | Penyusunan kueri analitik DuckDB dan optimasi partisi Parquet |
| Ferdhie Fadhilla Ardiansyah | Desain antarmuka Streamlit, visualisasi Plotly, dan deployment ke HF Spaces |
