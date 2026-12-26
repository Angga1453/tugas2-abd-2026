# Pemantauan Metrik Operasional Indonesia

Dashboard analitik interaktif untuk tugas Analisis Big Data. Project menggunakan Python, DuckDB, Polars, Streamlit, dan Plotly untuk memproses serta mengeksplorasi dataset sintetis berukuran lebih dari satu juta baris.

> **Penting tentang data:** dataset yang dihasilkan project ini bersifat sintetis/demonstrasi. Data bukan statistik resmi pemerintah, bukan catatan operasional perusahaan, dan tidak boleh ditafsirkan sebagai gambaran kondisi nyata Indonesia.

## Aplikasi dan dataset

- **Dashboard live:** https://tugas2-abd-2026-bjg7xfd3yuexr3v4eukyf7.streamlit.app/
- **Hugging Face Dataset:** https://huggingface.co/datasets/Dino179/tugas2-abd-2026-dataset
- **File Parquet:** https://huggingface.co/datasets/Dino179/tugas2-abd-2026-dataset/resolve/main/metrik_operasional.parquet
- **Link Youtube:** https://youtu.be/FCtriknKkjk

Aplikasi di-host pada Render sesuai arahan dosen. Instance gratis dapat mengalami cold start setelah tidak menerima trafik, sehingga pemuatan pertama mungkin membutuhkan waktu lebih lama.

## Fitur

- Pembuatan dataset sintetis >1.000.000 baris langsung ke Parquet menggunakan DuckDB.
- Validasi skema, konversi tipe, penanganan nilai kosong, dan penghapusan ID duplikat dengan Polars.
- Query/agregasi DuckDB dan transformasi Polars.
- Dashboard Streamlit dengan filter wilayah, kategori, dan tanggal.
- Enam visualisasi, lima insight deskriptif, deteksi pencilan IQR, dan evaluasi Isolation Forest.
- Pengujian otomatis melalui pytest dan GitHub Actions.

## Menjalankan secara lokal

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/build_dataset.py --output data/processed/metrik_operasional.parquet --rows 1200000
streamlit run app.py
```

Jika file Parquet lokal tersedia, aplikasi membacanya melalui `DATASET_PARQUET_PATH`. Jika tidak ada, aplikasi lokal menggunakan generator data demonstrasi.

## Deployment ke Render

Repository ini menyediakan `render.yaml` untuk membuat **Render Web Service** berbasis Docker.

1. Dataset Parquet dipublikasikan pada Hugging Face Dataset Repository (tautan di atas).
2. Di Render, pilih **New → Blueprint** dan hubungkan repository GitHub ini.
3. Isi `DATASET_PARQUET_URL` dengan URL unduhan langsung Parquet yang tercantum di atas.
4. Deploy dan pastikan health check `/_stcore/health` berhasil.
5. Akses aplikasi melalui tautan dashboard live di bagian **Aplikasi dan dataset**.

Aplikasi mengunduh Parquet ke penyimpanan sementara `/tmp` saat startup. File tersebut dapat hilang ketika instance restart, sehingga aplikasi akan mengunduh ulang dari URL dataset. Jangan mengandalkan filesystem Render Free untuk penyimpanan permanen.

**Catatan kapasitas:** Render Free memiliki keterbatasan memori dan instance dapat tidur saat tidak menerima trafik. Dataset yang sangat besar dapat menyebabkan aplikasi kehabisan memori, terutama saat dashboard mengonversi seluruh data ke Pandas untuk visualisasi. Ukuran file dan pemakaian memori wajib diuji setelah dataset tersedia.

## Evaluasi model

```bash
python scripts/evaluate_model.py --input data/processed/metrik_operasional.parquet --sample-size 100000
```

Label `is_anomaly` hanya dipakai sebagai target evaluasi, bukan sebagai fitur model. Evaluasi ini mengukur kemampuan mendeteksi anomali buatan pada data sintetis, bukan kinerja pada kejadian dunia nyata.

## Pengujian dan kualitas kode

```bash
pytest -q
ruff check app.py src scripts tests --select=E9,F63,F7,F82
python -m compileall -q app.py src scripts
```

GitHub Actions menjalankan kompilasi, linting, dan tes pada push serta pull request.

## Docker lokal

```bash
docker build -t metrik-operasional .
docker run --rm -p 8501:10000 metrik-operasional
```

Buka `http://localhost:8501`.

## Dataset, privasi, dan etika

Dataset saat ini bersifat sintetis dan tidak memuat data pribadi nyata. Jika dataset diganti dengan data nyata, tim wajib memastikan dasar pemrosesan yang sah, minimisasi data, pembatasan akses, keamanan penyimpanan, dan kepatuhan terhadap UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi. Jangan mengunggah data pribadi atau data rahasia ke repository publik.

## Anggota kelompok dan pembagian peran

Pembagian peran dan wilayah kerja setiap anggota dicantumkan pada [identitas.md](identitas.md). Pembagian ini menjadi acuan pembagian pekerjaan dan bukti kontribusi melalui commit serta pull request masing-masing anggota.

## Video demo

Video demo berdurasi 3–5 menit akan ditautkan di sini setelah selesai direkam dan diunggah ke Google Drive atau YouTube. Satu orang perwakilan dapat menjadi presenter selama video memperlihatkan aplikasi dan menjelaskan alur data, fitur utama, insight, serta hasil pengujian/model. Tautan video harus dapat diakses oleh dosen.

**Tautan video:** *menunggu proses perekaman.*

## Pernyataan penggunaan AI

Project ini dibantu AI untuk penyusunan dan peninjauan kode, pengembangan pipeline, visualisasi, pengujian, dan dokumentasi. Seluruh anggota tim wajib memeriksa, menjalankan, memahami, dan mampu menjelaskan implementasi akhir sesuai ketentuan dosen.
