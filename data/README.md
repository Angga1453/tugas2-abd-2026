# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

---

## Informasi Dataset Kelompok

- **Nama Dataset:** Synthetic Indonesian Operational Metrics
- **Sumber Data:** Dibangkitkan langsung oleh `app.py` untuk demonstrasi, bukan data real-world resmi
- **Ukuran Data:** Sekitar 1.200.000 baris ketika data sintesis dimuat
- **Jumlah Baris:** 1.200.000 baris
- **Format File:** Tabel in-memory; mendukung ekspor Parquet/CSV

---

## Instruksi Pengunduhan & Penyiapan Data

Untuk menggunakan data produksi atau dataset resmi, unduh file ke `data/raw/` dan hubungkan melalui DuckDB reader. Folder `data/raw/` dan seluruh file `.csv`, `.parquet`, `.zip`, dan `.tar.gz` diabaikan oleh Git, sesuai `.gitignore`.

---

## Skema Struktur Kolom Data

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `tanggal` | Date | Tanggal pencatatan observasi |
| `wilayah` | Utf8 | Nama provinsi / kota / stasiun |
| `kategori` | Utf8 | Pengelompokan jenis data |
| `nilai_metrik` | Float64 | Angka pengukuran utama |
