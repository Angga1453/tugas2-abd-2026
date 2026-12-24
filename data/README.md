# Dataset metrik operasional (sintetis)

Data **sintetis** untuk demonstrasi, bukan data resmi dan tidak memuat data pribadi.

## Membuat ulang
    python scripts/build_dataset.py --output data/processed/metrik_operasional.parquet --rows 1200000

Skrip memakai DuckDB dan menulis Parquet (Zstandard) tanpa memuat data ke Pandas.
File Parquet tidak di-commit; dipublikasikan di
https://huggingface.co/datasets/Dino179/tugas2-abd-2026-dataset

## Cara dibaca aplikasi
`src/queries.py` membaca Parquet lewat `hf://` dengan DuckDB.
Variabel `DATA_PATH` dapat dipakai untuk menunjuk berkas lokal.

## Kolom
`id`, `tanggal`, `wilayah` (8 nilai), `kategori` (3 nilai), `nilai_metrik`, `is_anomaly`.

## Validasi
Skema dan tipe diperiksa, ID duplikat dibuang, nilai kosong ditangani (`src/quality.py`).
