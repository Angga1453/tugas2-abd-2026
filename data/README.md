# Dataset — Pemantauan Metrik Operasional Indonesia

Dataset pada proyek ini merupakan **data sintetis/demonstrasi**, bukan data resmi pemerintah atau data operasional perusahaan nyata.

## Pembuatan

Jalankan dari root repository:

```bash
python scripts/build_dataset.py --output data/processed/metrik_operasional.parquet --rows 1200000
```

Skrip menggunakan DuckDB untuk membangun dan menulis Parquet terkompresi Zstandard. Dataset berisi lebih dari satu juta baris dan kolom:
- `id`: identifier baris.
- `tanggal`: tanggal sintetis.
- `wilayah`: satu dari delapan wilayah simulasi.
- `kategori`: salah satu dari tiga kategori.
- `nilai_metrik`: nilai numerik sintetis non-negatif.
- `is_anomaly`: label ground-truth untuk anomali sintetis yang disisipkan secara deterministik.

## Dashboard

Secara default aplikasi mencari `data/processed/metrik_operasional.parquet`. Lokasi alternatif dapat diberikan melalui environment variable `DATASET_PARQUET_PATH`. Jika file belum tersedia, aplikasi menggunakan generator data demonstrasi in-memory.

Jangan commit file Parquet besar ke Git. Simpan dataset pada HuggingFace Datasets atau penyimpanan yang ditentukan dosen, lalu unduh/letakkan file Parquet sebelum deployment.

## Kualitas dan etika data

Data tidak merepresentasikan individu, transaksi, instansi, atau kondisi wilayah nyata. Jangan menafsirkan angka sebagai indikator resmi atau membuat klaim kebijakan berdasarkan data sintetis.
