# Pemantauan Metrik Operasional Indonesia

Dashboard analitik interaktif untuk tugas Analisis Big Data. Project menggunakan Python, DuckDB, Polars, Streamlit, dan Plotly untuk memproses serta mengeksplorasi dataset sintetis berukuran lebih dari satu juta baris.

> **Penting tentang data:** dataset yang dihasilkan project ini bersifat sintetis/demonstrasi. Data bukan statistik resmi pemerintah, bukan catatan operasional perusahaan, dan tidak boleh ditafsirkan sebagai gambaran kondisi nyata Indonesia.

## Fitur

- Pembuatan dataset sintetis >1.000.000 baris langsung ke Parquet menggunakan DuckDB.
- Validasi skema, konversi tipe, penanganan nilai kosong, dan penghapusan ID duplikat dengan Polars.
- Query/agregasi DuckDB dan transformasi Polars.
- Dashboard Streamlit dengan filter wilayah, kategori, dan tanggal.
- Enam visualisasi: tren harian + moving average, box plot, pie chart, histogram, heatmap, dan ranking wilayah.
- Lima insight deskriptif yang dihitung dari filter aktif.
- Deteksi pencilan IQR.
- Evaluasi Isolation Forest dengan train/test split serta precision, recall, dan F1 terhadap label anomali sintetis.
- Pengujian otomatis melalui pytest dan GitHub Actions.

## Teknologi

Python 3.12, Streamlit, DuckDB, Polars, PyArrow, Plotly, scikit-learn, pytest, dan Ruff.

## Menjalankan secara lokal

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/build_dataset.py --output data/processed/metrik_operasional.parquet --rows 1200000
streamlit run app.py
```

Jika file Parquet tidak tersedia, aplikasi menggunakan generator demo in-memory. Untuk deployment, siapkan file Parquet pada storage eksternal dan atur `DATASET_PARQUET_PATH` agar menunjuk file yang tersedia pada runtime.

## Evaluasi model

```bash
python scripts/evaluate_model.py --input data/processed/metrik_operasional.parquet --sample-size 100000
```

Label `is_anomaly` hanya dipakai sebagai target evaluasi, bukan sebagai fitur model. Hasil metrik bergantung pada data dan random seed yang digunakan. Evaluasi ini mengukur kemampuan mendeteksi anomali buatan pada data sintetis, bukan kinerja pada kejadian dunia nyata.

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
docker run --rm -p 8501:8501 metrik-operasional
```

Buka `http://localhost:8501`.

## Deployment dan dataset

- **Dashboard Streamlit Community Cloud:** belum dideploy; URL perlu ditambahkan setelah pemilik repository menyelesaikan deployment.
- **HuggingFace Datasets:** belum dipublikasikan; URL dataset perlu ditambahkan setelah upload.
- HuggingFace digunakan untuk hosting dataset Parquet, bukan sebagai platform dashboard pada instruksi deployment terbaru.

Langkah yang membutuhkan akun pemilik:
1. Buat dataset repository pada HuggingFace dan unggah Parquet (atau gunakan mekanisme storage yang ditetapkan dosen).
2. Deploy repository ini ke Streamlit Community Cloud.
3. Atur path dataset atau secrets/URL yang diperlukan pada konfigurasi deployment.
4. Masukkan URL dashboard dan dataset di bagian tautan produk di atas.

## Lima insight

Lima insight dihitung dinamis pada tab Insight dari kombinasi filter aktif: kategori dengan catatan terbanyak, wilayah dengan rata-rata tertinggi, wilayah dengan rata-rata terendah, hari dengan rata-rata tertinggi, dan hari dengan rata-rata terendah. Angka aktual muncul pada dashboard setelah dataset dimuat; tidak dicantumkan sebagai klaim statis di README.

## Privasi, etika, dan UU PDP

Data yang digunakan adalah data sintetis dan tidak memuat data pribadi nyata. Jika dataset diganti dengan data nyata, tim wajib memastikan dasar pemrosesan yang sah, minimisasi data, pembatasan akses, keamanan penyimpanan, dan kepatuhan terhadap UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi. Jangan mengunggah data pribadi atau data rahasia ke repository publik.

## Anggota kelompok dan kontribusi

Nama, NIM, dan akun GitHub tercantum pada [identitas.md](identitas.md). Pembagian peran perlu disepakati dan dikonfirmasi seluruh anggota sebelum final submission; jangan menyimpulkan peran hanya dari riwayat commit.

## Video demo

Belum tersedia. Tim perlu merekam video berdurasi 3–5 menit yang memperlihatkan filter, visualisasi, insight, alur dataset, dan hasil pengujian/model.

## Pernyataan penggunaan AI

Project ini dibantu AI untuk penyusunan dan peninjauan kode, pengembangan pipeline, visualisasi, pengujian, dan dokumentasi. Seluruh anggota tim wajib memeriksa, menjalankan, memahami, dan mampu menjelaskan implementasi akhir sesuai ketentuan dosen.
