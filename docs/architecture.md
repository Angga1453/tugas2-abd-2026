# Arsitektur Produk Data — Pemantauan Metrik Operasional

## Ringkasan

Aplikasi Streamlit menganalisis dataset sintetis berukuran 1.200.000 baris. Dataset bukan data resmi pemerintah atau perusahaan. DuckDB digunakan untuk pembuatan/kueri Parquet dan Polars untuk transformasi kolom, filter, agregasi, serta moving average.

## Alur data

```mermaid
flowchart TD
  A[Generator DuckDB] --> B[Parquet Zstandard]
  B --> C[Validasi dan cleaning Polars]
  C --> D[Agregasi dan analitik]
  D --> E[Streamlit cache]
  E --> F[Plotly dashboard]
  D --> G[Evaluasi Isolation Forest]
  G --> H[Precision, Recall, F1]
```

## Pipeline dan kualitas

- `scripts/build_dataset.py` menulis Parquet langsung dari DuckDB agar dataset besar tidak perlu dibangun sebagai satu DataFrame Python terlebih dahulu.
- `src/quality.py` memeriksa kolom wajib, mengonversi tipe, membuang ID/tanggal tidak valid, menghapus ID duplikat, dan mengimputasi nilai numerik kosong menggunakan median.
- File Parquet tidak disimpan dalam Git; gunakan penyimpanan dataset eksternal dan variabel `DATASET_PARQUET_PATH` untuk menunjuk file di lingkungan deployment.

## Analitik

- Dashboard menyediakan tren harian dan MA-7, box plot, pie chart, histogram, heatmap, dan ranking wilayah (enam jenis visualisasi).
- Lima insight dihitung secara dinamis dari filter aktif dan bersifat deskriptif, bukan kausal.
- `src/model.py` menyediakan evaluasi Isolation Forest terhadap label anomali sintetis dengan train/test split dan precision, recall, F1. Label tidak digunakan sebagai fitur model.

## Deployment dan keterbatasan

Aplikasi ditujukan untuk Streamlit Community Cloud. HuggingFace Datasets digunakan sebagai penyimpanan dataset, bukan hosting dashboard. Dataset demonstrasi tidak boleh dipresentasikan sebagai data dunia nyata. Pengaturan URL dataset dan secrets dilakukan oleh pemilik akun saat deployment.
