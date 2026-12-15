# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

---

## Informasi Dataset Kelompok

- **Nama Dataset:** NYC TLC Trip Record Data — Yellow Taxi, Januari–Maret 2025 (+ Taxi Zone Lookup Table)
- **Sumber Data:**
  - Halaman resmi: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
  - Kamus data resmi: https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf
  - Tabel zona: https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
- **Ukuran File Mentah:** 189.48 MB untuk tiga file Parquet
- **Jumlah Baris:** 11.198.026 juta baris. **>1 Juta Baris terpenuhi** 
- **Format File:** Parquet (data perjalanan, satu file per bulan) dan CSV (tabel zona)
- **Hasil Verifikasi Skala Data:** Persyaratan lebih dari 1 juta baris terpenuhi.
- **Ketersediaan Lookup Zona:** Tersedia.
- **Ketersediaan Shapefile ZIP:** Tidak tersedia.
---

## Instruksi Pengunduhan & Penyiapan Data

Cara utama (otomatis; mengecek ukuran dulu dan membatalkan jika total >600 MB), dijalankan dari root repo:

```bash
python -m src.download_data               # unduh yellow_tripdata_2025-01..03 + taxi_zone_lookup.csv ke data/raw/
python -m src.download_data --verify      # hitung baris & ukuran sebagai bukti syarat skala
# python -m src.download_data --with-shapefile   # (Phase 3) tambah taxi_zones.zip untuk peta
python -m src.cleaning.clean # Membersihkan dataset 
```

Cara manual (alternatif):

```bash
curl -L -o data/raw/yellow_tripdata_2025-01.parquet https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet
curl -L -o data/raw/yellow_tripdata_2025-02.parquet https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-02.parquet
curl -L -o data/raw/yellow_tripdata_2025-03.parquet https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-03.parquet
curl -L -o data/raw/taxi_zone_lookup.csv https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
```

File disimpan di `data/raw/`, yang sudah diabaikan oleh `.gitignore`.

Setelah Parquet bersih tersedia, jalankan dari root repository:

```bash
python scripts/evaluate_forecast.py --parquet data/processed/trips_2025q1.parquet # Mengevaluasi baseline forecasting

```
Evaluasi menggunakan pemisahan kronologis 80% hari awal sebagai data latih dan 20% hari akhir sebagai data uji. Baseline memprediksi jumlah perjalanan dengan rerata historis untuk weekday yang sama. Metrik yang dilaporkan adalah MAE dan RMSE. Ini merupakan baseline pembanding, bukan klaim model produksi.
---

## Skema Struktur Kolom Data

**A. Lapisan tabel `transaksi`** (view DuckDB yang dipakai `src/queries.py`; definisi SQL di `docs/architecture.md`, bagian 4.1):

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `timestamp` | Datetime | Waktu argo mulai (penjemputan), dari `tpep_pickup_datetime` |
| `tanggal` | Date | Tanggal penjemputan |
| `wilayah` | Utf8 | Nama zona taksi penjemputan (`Zone`, hasil join dari `PULocationID`) |
| `borough` | Utf8 | Wilayah induk zona (`Borough`) |
| `kategori` | Utf8 | Jenis pembayaran (Flex Fare, Kartu kredit, Tunai, Tanpa biaya, Sengketa, Tidak diketahui, Dibatalkan) |
| `nilai_metrik` | Float64 | Tarif waktu-jarak versi argo dalam USD (`fare_amount`) |
| `durasi_menit` | Float64 | Lama perjalanan dalam menit (turunan: pengantaran − penjemputan) |
| `trip_distance` | Float64 | Jarak perjalanan dalam mil menurut argo |
| `total_amount` | Float64 | Total tagihan penumpang (tidak termasuk tip tunai) |
| `tip_amount` | Float64 | Tip; terisi otomatis hanya untuk tip kartu kredit, tip tunai tidak tercatat |
| `passenger_count` | Float64 | Jumlah penumpang yang diisi pengemudi (bisa kosong) |

**B. Kolom data mentah penting** (`yellow_tripdata_2025-MM.parquet`, sesuai dengan kamus data resmi TLC):

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `tpep_pickup_datetime` | Datetime | Waktu argo dinyalakan |
| `tpep_dropoff_datetime` | Datetime | Waktu argo dimatikan |
| `PULocationID` | Int | ID zona taksi tempat argo dinyalakan |
| `DOLocationID` | Int | ID zona taksi tempat argo dimatikan |
| `payment_type` | Int | Kode jenis pembayaran (0 Flex Fare, 1 Kartu kredit, 2 Tunai, 3 Tanpa biaya, 4 Sengketa, 5 Tidak diketahui, 6 Dibatalkan) |
| `RatecodeID` | Int | Kode tarif akhir (1 Standar, 2 JFK, 3 Newark, 4 Nassau/Westchester, 5 Negosiasi, 6 Grup, 99 Tidak diketahui) |
| `cbd_congestion_fee` | Float64 | Biaya per perjalanan untuk Congestion Relief Zone MTA, berlaku sejak 5 Januari 2025 |

**C. Dokumentasi Dataset di HuggingFace**
https://huggingface.co/datasets/FarrelElian/trips_2025q1/trips_2025q1.parquet


## Proses Pembersihan Data

Pembersihan dataset dilakukan menggunakan DuckDB melalui skrip `src/cleaning/clean.py`. Proses ini membaca tiga file Parquet perjalanan Yellow Taxi dari `data/raw/` dan menggabungkannya berdasarkan nama kolom.

Tahapan pembersihan meliputi:

1. **Penyeragaman kolom:** Mengubah nama kolom waktu penjemputan menjadi `timestamp` dan `fare_amount` menjadi `nilai_metrik`, serta menghitung durasi perjalanan dalam detik.
2. **Pemeriksaan kualitas:** Menghitung nilai kosong pada kolom wajib dan mendeteksi duplikasi identitas perjalanan.
3. **Validasi waktu:** Mempertahankan perjalanan dalam periode 1 Januari sampai 31 Maret 2025.
4. **Validasi durasi:** Mempertahankan perjalanan dengan durasi antara 1 sampai 180 menit.
5. **Validasi jarak:** Mempertahankan perjalanan dengan jarak lebih dari 0 dan kurang dari 100 mil.
6. **Validasi tarif:** Mempertahankan perjalanan dengan nilai tarif lebih dari 0 dan kurang dari 500 USD.
7. **Penanganan nilai kosong:** Mengeluarkan baris yang tidak memiliki timestamp, PULocationID, DOLocationID, atau payment_type.
8. **Penggabungan tabel zona:** Menggabungkan data perjalanan dengan `taxi_zone_lookup.csv` menggunakan `PULocationID` untuk mendapatkan nama zona dan borough.
9. **Penghapusan duplikasi:** Menggunakan `row_number()` dan `QUALIFY` untuk mempertahankan satu baris pada setiap identitas perjalanan.

Data hasil pembersihan disimpan dalam:

`data/processed/trips_2025q1.parquet`

File disimpan menggunakan format Parquet dengan kompresi Zstandard (`zstd`) dan pengurutan berdasarkan timestamp.

Laporan hasil pembersihan disimpan dalam:

`reports/cleaning_report.json`

Laporan tersebut mencatat jumlah baris mentah, jumlah baris bersih, jumlah baris yang dibuang, statistik nilai kosong, duplikasi, dan ukuran file hasil.

### Menjalankan Proses Pembersihan

Jalankan perintah berikut dari root repository:

```bash
python -m src.cleaning.clean
```

### Pengujian Out-of-Core Processing

Pengujian out-of-core processing dilakukan menggunakan DuckDB dengan konfigurasi batas penggunaan memori sebesar 512 MB dan direktori penyimpanan sementara `data/temp`.

Pengujian dijalankan pada pipeline cleaning yang memproses 11.198.026 baris data perjalanan taksi. Selama proses berlangsung, dilakukan pemantauan terhadap jumlah dan ukuran file pada direktori temporary.

Hasil pemantauan menunjukkan bahwa file sementara bertambah hingga 7 file dengan total ukuran maksimum teramati sebesar 213,88 MB. Menjelang proses selesai, jumlah dan ukuran file sementara berkurang.

Hasil tersebut menunjukkan adanya aktivitas penggunaan penyimpanan sementara selama pemrosesan data berskala besar. Hal ini mendukung penerapan strategi out-of-core processing melalui DuckDB untuk membantu mengelola kebutuhan memori ketika memproses dataset berukuran besar.

Bukti:
13:51:45 | Jumlah file: 0 | Ukuran: 0 MB
13:51:50 | Jumlah file: 6 | Ukuran: 16.97 MB
13:51:52 | Jumlah file: 7 | Ukuran: 213.88 MB
13:51:53 | Jumlah file: 7 | Ukuran: 213.88 MB
13:51:54 | Jumlah file: 7 | Ukuran: 213.88 MB
13:51:55 | Jumlah file: 7 | Ukuran: 213.88 MB
13:51:56 | Jumlah file: 5 | Ukuran: 210.09 MB
13:51:57 | Jumlah file: 5 | Ukuran: 210.09 MB
13:51:58 | Jumlah file: 5 | Ukuran: 210.09 MB
13:51:59 | Jumlah file: 6 | Ukuran: 210.09 MB
13:52:00 | Jumlah file: 7 | Ukuran: 212.38 MB
13:52:01 | Jumlah file: 7 | Ukuran: 212.53 MB
13:52:02 | Jumlah file: 7 | Ukuran: 212.53 MB
13:52:03 | Jumlah file: 7 | Ukuran: 212.53 MB
13:52:04 | Jumlah file: 3 | Ukuran: 169.94 MB
13:52:05 | Jumlah file: 1 | Ukuran: 0 MB
13:52:06 | Jumlah file: 1 | Ukuran: 0 MB
13:52:08 | Jumlah file: 0 | Ukuran: 0 MB

