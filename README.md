# Tugas 2: Data Product — Dashboard Analitik Interaktif

Template repositori tim untuk **Tugas 2** mata kuliah **Analisis Big Data** (S1 Teknik Informatika / Sistem Informasi).

---

## Informasi Umum

| Parameter | Keterangan |
|-----------|------------|
| **Tipe Tugas** | Kelompok (2–3 Mahasiswa) |
| **Diumumkan** | Pertemuan 8 (Phase 1); repositori dibagikan Pertemuan 9 |
| **Platform Pengumpulan** | GitHub (fork dari [`UMM-GURU/tugas2-abd-2026`](https://github.com/UMM-GURU/tugas2-abd-2026)) & Streamlit Community Cloud |
| **Bobot Penilaian** | 30% dari Nilai Akhir Mata Kuliah (Sub-CPMK 3 dan 4) |
| **Deadline Final** | Minggu 14 |

---

## Jenis Data

- Data **tabular** (CSV/Parquet), minimal >1 juta baris atau >500 MB, dengan kolom waktu dan kategori/wilayah.
- Data **teks** (ulasan, tweet, berita) boleh, asalkan tiap baris punya metadata (waktu, kategori/wilayah) dan dihitung per dokumen.
- Pemrosesan NLP (sentimen, topik, kata kunci) dilakukan **offline**; dashboard hanya membaca hasilnya dalam Parquet.
- Korpus teks murni tanpa metadata **tidak diterima**.

---

## Tahapan Milestone Pengerjaan (Incremental Milestones)

| Fase | Diberikan | Target Check-in | Deliverable Utama |
|------|:---------:|:---------------:|-------------------|
| **Phase 1: Pitch dan Architecture** | Pertemuan 8 | Pertemuan 10 | Pembentukan tim, fork repositori dan pengisian `identitas.md`, pengajuan proposal topik dan skema arsitektur data di `docs/architecture.md`. |
| **Phase 2: Data Pipeline dan Query Engine** | Pertemuan 10 | Pertemuan 11 | Integrasi DuckDB/Polars backend, skrip ekstraksi data dan caching efisien siap dihubungkan ke Streamlit. |
| **Phase 3: Streamlit UI dan Deploy** | Pertemuan 11 | Pertemuan 12 | Prototype dashboard live di Streamlit Community Cloud, CI hijau di GitHub Actions, pengujian interaktivitas widget dan chart Plotly. |
| **Final Release dan Presentasi** | Pertemuan 12 | Minggu 14 | Final deployment production, video demo 3–5 menit, penyelesaian laporan `README.md`. Presentasi tim bergiliran mulai Minggu 12/13, selesai paling lambat Minggu 14. |

---

## Persiapan GitHub

### 1. Fork Repositori Tugas (oleh satu anggota)

Anggota yang berperan **Repo & Deploy Maintainer** melakukan fork repositori berikut ke akun GitHub-nya. Di repo milik akun pribadi, hanya pemilik yang bisa mengatur *Settings* (branch protection, GitHub Actions), jadi pemilik fork sebaiknya sekaligus Maintainer:

https://github.com/UMM-GURU/tugas2-abd-2026

1. Login ke GitHub dan buka repositori di atas.
2. Klik tombol **Fork** di pojok kanan atas.
3. Hasil fork akan berada di `https://github.com/USERNAME-MAINTAINER/tugas2-abd-2026`.

### 2. Tambahkan Anggota Lain sebagai Collaborator

Pada repositori hasil fork, buka **Settings → Collaborators → Add people**, lalu undang akun GitHub anggota lain. Setiap anggota wajib menerima undangan tersebut agar dapat melakukan push.

### 3. Clone Repositori

Setiap anggota melakukan clone repositori hasil fork milik ketua:

```bash
git clone https://github.com/USERNAME-MAINTAINER/tugas2-abd-2026.git
cd tugas2-abd-2026
```

### 4. Isi `identitas.md`

Isi nama, NIM, dan akun GitHub seluruh anggota pada file [`identitas.md`](identitas.md), lalu commit dan push sebagai commit pertama kelompok:

```bash
git add identitas.md
git commit -m "Isi identitas kelompok"
git push origin main
```

Kontribusi setiap anggota dinilai dari riwayat commit, jadi pastikan akun GitHub yang dicantumkan sama dengan akun yang digunakan untuk commit.

---

## Anggota Kelompok dan Peran

Identitas lengkap (nama, NIM, akun GitHub, peran) dicantumkan di [`identitas.md`](identitas.md). Setiap anggota memegang **satu peran**, dan peran itulah dasar nilai perorangan (lihat [Penilaian](#penilaian)).

| No | Nama | Peran | Wilayah Kerja Utama |
|:--:|------|-------|---------------------|
| 1 | Putera Farrel Elian | **Data Backend** | `src/`, `tests/`, `data/README.md`, dataset di HuggingFace Datasets |
| 2 | Radhiya Astifa | **Aplikasi Frontend** | `app.py`, `pages/` (jika ada), `.streamlit/config.toml` |
| 3 | Fatimatus Zahroh | **Repo & Deploy Maintainer** | `.github/`, `Dockerfile`, `requirements.txt`, `README.md`, pengaturan repo dan Streamlit Community Cloud |

Kelompok 2 orang: salah satu anggota merangkap **Repo & Deploy Maintainer**.

---

## Tautan Produk Data

- **Live Dashboard (Streamlit Community Cloud):** `https://nyc-taxi-abd.streamlit.app`
- **Dataset Olahan (HuggingFace Datasets):** `https://huggingface.co/datasets/FarrelElian/trips_2025q1`
- **Video Demo (3–5 Menit):** `https://youtu.be/[video_id]` atau Google Drive Link

---

## Prasyarat dan Menjalankan Dashboard Secara Lokal

### 1. Menjalankan Langsung dengan Python (Lokal)
```bash
pip install -r requirements.txt
streamlit run app.py
```
Akses dashboard di browser melalui: `http://localhost:8501`

### 2. Menjalankan di Lingkungan Docker (bukti reprodusibilitas)
```bash
docker build -t bigdata-dashboard .
docker run -p 8501:8501 bigdata-dashboard
```

---

## Deploy dan CI/CD

Langkah lengkap ada di **[`docs/tutorial_deploy.md`](docs/tutorial_deploy.md)**. Ringkasnya:

```text
branch fitur ──PR──▶ GitHub Actions (lint + test) ──lolos + review──▶ merge ke main ──▶ Streamlit Community Cloud deploy otomatis
                                                                                          │
                                         dataset olahan (Parquet) di HuggingFace Datasets ┘  dibaca lewat hf://
```

Streamlit Community Cloud **tidak memakai Docker**: environment dibangun dari `requirements.txt` (dan `packages.txt` untuk paket sistem). `Dockerfile` tetap dipertahankan untuk menjalankan dashboard secara lokal dan dinilai sebagai bukti reprodusibilitas.

---

## Struktur Folder Repositori

```text
.
├── .github/
│   ├── scripts/
│   │   └── bangunkan_app.py     # Membuka dashboard agar tidak tidur (dipakai jaga_app_aktif.yml)
│   └── workflows/
│       ├── lint_check.yml       # CI GitHub Actions: compile, lint, test
│       └── jaga_app_aktif.yml   # Cron setiap 6 jam: jaga dashboard Streamlit tetap aktif
├── data/
│   └── README.md                # Petunjuk pengunduhan dataset besar
├── docs/
│   ├── architecture.md          # Dokumen Pitch & Arsitektur Data Product (Phase 1)
│   └── tutorial_deploy.md       # Tutorial deploy & CI/CD (Phase 3)
├── src/
│   └── queries.py               # Modul kueri DuckDB dan transformasi Polars
├── tests/
│   └── test_queries.py          # Test otomatis (pytest), dijalankan CI
├── app.py                       # Skrip utama aplikasi Streamlit
├── Dockerfile                   # Container untuk menjalankan lokal (bukan untuk deploy)
├── identitas.md                 # Nama, NIM, akun GitHub, dan peran anggota
├── requirements.txt             # Daftar pustaka Python (juga dipakai Streamlit Community Cloud)
└── README.md                    # Laporan utama proyek tim
```

---

## Insight Utama

Tuliskan minimal 5 temuan yang didukung data dari dashboard (satu butir per temuan, sebutkan angka/grafiknya).

Tuliskan minimal 5 temuan yang didukung data dari dashboard (satu butir per temuan, sebutkan angka/grafiknya).

1. **Volume perjalanan naik 17,7% dari Januari ke Maret 2025.** Jumlah perjalanan naik dari 3.241.682 (Januari) menjadi 3.296.098 (Februari, +1,68%) dan 3.814.178 (Maret, +15,72%). Grafik moving average 7 hari juga menunjukkan tren naik, dari sekitar 90 ribu perjalanan per hari pada awal Januari menjadi sekitar 125 ribu per hari pada pertengahan Maret. Hari tersibuk adalah 1 Maret 2025 dengan 152.232 perjalanan. *(Kartu KPI; tab Tren temporal: tabel Ringkasan bulanan dan grafik moving average 7 hari)*

2. **Permintaan memuncak pada sore hari kerja dan malam akhir pekan.** Peta panas hari × jam menunjukkan perjalanan paling padat pada pukul 17.00–20.00 di hari kerja, sedangkan pada Sabtu dan Minggu aktivitas tetap tinggi hingga dini hari (pukul 00.00–02.00). Waktu paling sepi adalah dini hari pukul 03.00–05.00 di hari kerja. *(Tab Tren temporal: Pola perjalanan berdasarkan hari dan jam)*

3. **Kartu kredit mendominasi pembayaran (71,9%).** Pembayaran kartu kredit mencakup 71,9% perjalanan, disusul Flex Fare 17,1% dan tunai 10,2%; kategori Sengketa dan Tanpa biaya kurang dari 1%. Karena tip tunai tidak tercatat di data TLC, analisis tip hanya dapat diandalkan untuk perjalanan kartu kredit. *(Tab Distribusi & anomali: Komposisi kategori pembayaran)*

4. **Manhattan adalah pusat permintaan taksi kuning.** Sekitar 9 juta dari 10,35 juta perjalanan (±87%) dimulai di Manhattan, jauh di atas Queens (sekitar 0,8 juta) dan Brooklyn. Zona penjemputan tersibuk adalah Midtown Center (sekitar 480 ribu perjalanan), Upper East Side South, dan Upper East Side North; satu-satunya zona di luar Manhattan dalam 10 besar adalah JFK Airport (sekitar 395 ribu). *(Tab Analisis wilayah: Jumlah perjalanan per borough, 10 zona teratas, dan peta zona)*

5. **Perjalanan bandara menghasilkan tagihan tertinggi.** Hampir seluruh perjalanan dengan total tagihan terbesar berasal dari JFK Airport dan LaGuardia Airport, dengan jarak 60–83 mil dan total tagihan sekitar USD 560–630 per perjalanan, jauh di atas rata-rata tarif seluruh perjalanan sebesar USD 18,38. Tabel yang sama juga memperlihatkan perjalanan janggal (Flatiron, kategori Tanpa biaya, total USD 1.003,62), yang menunjukkan masih ada catatan tidak wajar meskipun data sudah dibersihkan. *(Kartu KPI Rata-rata tarif; tab Data detail: Cuplikan data perjalanan)*

6. **Sekitar 70–78% perjalanan dikenai biaya congestion pricing setelah kebijakan berlaku.** Persentase perjalanan dengan `cbd_congestion_fee` melonjak dari 0% pada hari-hari pertama Januari menjadi sekitar 70–78% per hari sejak 5 Januari 2025, ketika Congestion Relief Zone di Manhattan mulai berlaku, dan stabil hingga akhir Maret. Pada periode yang sama, rata-rata tarif juga naik dari USD 17,91 (Januari) menjadi USD 19,12 (Maret). *(Tab Data detail: Congestion Relief Zone; tab Tren temporal: Ringkasan bulanan)*

7. **Tidak ada hari dengan volume yang tergolong anomali.** Dengan metode IQR (Q1 − 1,5×IQR hingga Q3 + 1,5×IQR), seluruh volume harian Januari–Maret 2025 berada dalam batas normal, sehingga tidak ada titik yang ditandai sebagai anomali. Hari dengan volume terendah, sekitar 75–80 ribu perjalanan, terjadi pada minggu pertama Januari, bertepatan dengan periode libur awal tahun. *(Tab Distribusi & anomali: Deteksi anomali volume harian)*
---

## Etika Data dan UU PDP

Jelaskan apakah dataset memuat data pribadi (UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi), risiko yang mungkin muncul dari dashboard, dan cara tim melindunginya (misalnya anonimisasi, agregasi per wilayah, tidak menampilkan baris individu).

**Apakah dataset memuat data pribadi?** Dataset NYC TLC Yellow Taxi tidak memuat data pribadi secara langsung: tidak ada nama, nomor telepon, nomor kendaraan (medallion), ID pengemudi, maupun koordinat GPS. TLC menyatakan tidak mengumpulkan informasi tentang penumpang. Lokasi hanya tercatat sebagai salah satu dari 263 zona taksi yang kira-kira setara dengan satu lingkungan (neighborhood). Namun, UU No. 27 Tahun 2022 Pasal 1 angka 1 mendefinisikan data pribadi sebagai data tentang orang yang teridentifikasi atau *dapat diidentifikasi* secara tersendiri **atau dikombinasi dengan informasi lainnya**, dan Pasal 4 ayat (3) huruf f memasukkan "Data Pribadi yang dikombinasikan untuk mengidentifikasi seseorang". Karena itu, baris perjalanan individu (waktu jemput hingga detik, zona jemput dan antar, tarif) tetap kami perlakukan sebagai data yang berpotensi dapat diidentifikasi.

**Risiko dari dashboard.** Risiko utamanya adalah re-identifikasi: jika waktu dan zona sebuah perjalanan dicocokkan dengan informasi luar (misalnya foto atau unggahan media sosial seseorang yang naik taksi), perjalanan orang tersebut dapat ditebak. Ini pernah terjadi pada rilis data TLC tahun 2013, ketika hash MD5 nomor medallion berhasil dibongkar sehingga perjalanan dan penghasilan pengemudi terungkap, dan foto publik selebriti dipakai untuk merekonstruksi perjalanan mereka. Risiko lain adalah zona dengan jumlah perjalanan sangat sedikit, karena angka agregatnya lebih mudah dikaitkan ke individu.

**Cara tim melindunginya.**
- **Agregasi:** KPI, tren, distribusi, dan peta ditampilkan dalam bentuk agregat (per hari, jam, borough, zona, dan jenis pembayaran), bukan per orang.
- **Pembatasan baris individu:** tabel detail dan unduhan CSV dibatasi maksimum 1.000 baris hasil filter, sehingga dataset lengkap tidak dapat diunduh dari dashboard.
- **Tanpa penggabungan data luar:** tim tidak menggabungkan data perjalanan dengan sumber lain yang dapat mengidentifikasi orang (media sosial, data pengemudi, dan sejenisnya).
- **Tujuan terbatas:** data hanya dipakai untuk tujuan akademik (analisis pola permintaan taksi), sejalan dengan prinsip pemrosesan data pribadi yang terbatas dan spesifik dalam UU PDP.
- **Tidak ada rahasia di repositori:** konfigurasi sumber data disimpan di Secrets Streamlit Community Cloud, sedangkan `.env` dan `.streamlit/secrets.toml` diabaikan oleh `.gitignore`.

**Referensi:**
1. Undang-Undang Republik Indonesia Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi, Pasal 1 angka 1 dan Pasal 4. JDIH Kemenkeu: https://jdih.kemenkeu.go.id/download/46c17b53-4a45-411c-9b76-c6799e5769fc/UU_Nomor_27_Tahun_2022%20Perlindungan%20Data%20Pribadi.pdf
2. NYC Taxi & Limousine Commission, "TLC Trip Record Data": https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
3. NYC Taxi & Limousine Commission, "Raw Data" (pernyataan bahwa TLC tidak mengumpulkan informasi penumpang): https://www.nyc.gov/site/tlc/about/raw-data.page
4. NYC Open Data, "NYC Taxi Zones": https://catalog.data.gov/dataset/nyc-taxi-zones
5. Douriez, M., dkk. (2016). "Anonymizing NYC Taxi Data: Does It Matter?" IEEE DSAA: https://ieeexplore.ieee.org/document/7796899
6. Pandurangan, V. (2014). "On Taxis and Rainbows: Lessons from NYC's improperly anonymized taxi logs": https://medium.com/@vijayp/f6bc289679a1

---

## Penilaian

Tugas 2 menghasilkan **dua nilai per mahasiswa**: **Sub-CPMK 3** (analitik skala besar, model, dan evaluasi) dan **Sub-CPMK 4** (data app, deployment, Docker, dan etika data). Setiap nilai dihitung dari tiga komponen:

| Komponen | Bobot | Dinilai dari |
|----------|:-----:|--------------|
| **Produk tim** | 40% | Sama untuk semua anggota |
| **Peran perorangan** | 50% | Rubrik sesuai peran di `identitas.md`, hanya dari commit dan PR milik sendiri |
| **Pemahaman perorangan** | 10% | Tanya jawab saat presentasi tentang bagian yang dikerjakan sendiri |

Setiap kriteria dimulai dari 100 dan dikurangi dengan alasan tertulis, seperti Tugas 1. Bobot di tabel berikut adalah bobot di dalam Sub-CPMK yang sama.

### Produk Tim (40%)

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Skala data | 3 | 50% | Dataset > 1 juta baris atau > 500 MB, terverifikasi lewat tautan HF Datasets |
| Relevansi & insight | 3 | 50% | `docs/architecture.md` terisi; minimal 5 butir di bagian **Insight Utama** |
| Dashboard live & berfungsi | 4 | 40% | URL `*.streamlit.app` di README bisa dibuka; semua filter dan grafik berjalan saat demo |
| Video demo & presentasi | 4 | 35% | Video 3–5 menit (tautan di README); presentasi tim runtut dan tepat waktu |
| Etika data & UU PDP | 4 | 25% | Bagian **Etika Data dan UU PDP** di README: risiko data pribadi dan cara melindunginya |

### Video Presentasi

Presentasi kelompok **seluruhnya berupa video rekaman** berdurasi **3–4 menit**; tidak ada presentasi di kelas. Unggah ke YouTube (boleh *unlisted*) atau Google Drive yang bisa dibuka siapa saja, lalu cantumkan tautannya di **Tautan Produk Data**. Setiap anggota **tampil dan bersuara** menjelaskan bagian perannya sendiri; penjelasan ini menjadi nilai **Pemahaman perorangan** (anggota yang tidak tampil mendapat 0).

| Perkiraan waktu | Segmen | Penyaji | Wajib terlihat |
|---|---|---|---|
| 0:00–0:20 | Pembuka | bebas | Kelompok dan anggota, pertanyaan bisnis, sumber dan skala data (jumlah baris, ukuran) |
| 0:20–1:00 | Pipeline data | Data Backend | Alur data mentah → Parquet → HF Datasets, contoh query DuckDB, model dan metrik evaluasi (jika ada) |
| 1:00–2:30 | Demo dashboard | Aplikasi Frontend | Dibuka dari URL `*.streamlit.app` (bukan localhost), memakai filter, KPI dan grafik, **2–3 insight utama beserta angkanya** |
| 2:30–3:10 | Repo dan deploy | Maintainer | PR yang di-review, CI hijau, proteksi `main`, redeploy otomatis setelah merge, cron keep-alive, rilis `v1.0` |
| 3:10–3:40 | Etika dan penutup | bebas | Risiko data pribadi dan UU PDP, keterbatasan analisis, kesimpulan |

Nilai video dimulai dari 100 dan dikurangi:

| Temuan | Pengurangan |
|---|---|
| Durasi di luar 3:00–4:15 | −10 |
| Segmen wajib tidak ada | −10 per segmen |
| Demo dari localhost, bukan URL Streamlit Cloud | −15 |
| Insight hanya membaca grafik, tanpa angka dan maknanya | −10 |
| Suara atau tampilan tidak jelas | −5 |
| Tautan tidak ada atau tidak bisa dibuka | nilai video 0 |

Kelompok dengan anggota kurang dari tiga tetap menyajikan semua segmen.

**Dashboard harus tetap live** sampai nilai diumumkan: dosen membuka URL dan mencoba filter serta grafik sendiri (Langkah 8 tutorial menjaga aplikasi tidak tidur).

### Rubrik Peran (50%)

Bukti diambil dari **commit dan pull request akun GitHub Anda sendiri**: baris yang Anda tulis (dilihat dengan `git blame`) di wilayah peran Anda. Pekerjaan anggota lain di wilayah peran Anda tidak dihitung untuk Anda; membantu peran lain boleh, tetapi tidak menggantikan pekerjaan di peran sendiri.

**Data Backend** — wilayah: `src/`, `tests/`, `scripts/`, `notebooks/`, `data/README.md`

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Pipeline data skala besar | 3 | 40% | Skrip unduh dan pembersihan yang bisa dijalankan ulang; DuckDB/Polars (bukan Pandas); pemrosesan out-of-core; output Parquet; data besar tidak di-commit |
| Analitik lanjutan & evaluasi model | 3 | 35% | Minimal satu analitik lanjutan (ML, NLP/sentimen, forecasting, clustering, atau deteksi anomali) dengan data latih/uji, metrik evaluasi (F1, RMSE, AUC, dll.), dan strategi hemat memori |
| Kualitas data & test | 3 | 25% | Aturan validasi dan penanganan null/duplikat; minimal 3 test sendiri di `tests/` |
| Query engine untuk dashboard | 4 | 60% | `src/queries.py` dipakai `app.py`: kueri berparameter (`?`), agregasi di DuckDB, data dibaca dari HF Datasets (`hf://`) |
| Dokumentasi & publikasi data | 4 | 40% | `data/README.md` diisi sendiri; Parquet olahan dipublikasikan di HuggingFace Datasets |

**Aplikasi Frontend** — wilayah: `app.py`, `pages/`, `.streamlit/config.toml`

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Analisis & narasi insight | 3 | 100% | Minimal 5 narasi insight di dashboard yang menjelaskan grafik dan hasil model |
| Interaktivitas | 4 | 30% | Minimal 3 widget filter; hasil kosong ditangani dengan pesan, bukan error |
| Visualisasi | 4 | 35% | Minimal 6 grafik Plotly/Altair, minimal 3 jenis, dengan judul dan label sumbu |
| Performa & caching | 4 | 20% | `@st.cache_data`/`@st.cache_resource`; data mentah tidak dibaca langsung di aplikasi |
| Tata letak & KPI | 4 | 15% | Kartu KPI (`st.metric`), tab/kolom, filter di sidebar |

**Repo & Deploy Maintainer** — wilayah: `.github/`, `Dockerfile`, `requirements.txt`, `packages.txt`, `README.md`

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Reprodusibilitas & pengujian otomatis | 3 | 100% | `requirements.txt` dengan versi; CI menjalankan `pytest` dan hijau di `main`; README menjelaskan cara menjalankan |
| Alur kerja Git & pull request | 4 | 35% | Branch protection + status check wajib di `main`; minimal 5 PR di-merge, mayoritas di-review anggota lain; pesan commit bermakna |
| Deploy & Docker | 4 | 40% | Aplikasi live dari `main` di Streamlit Community Cloud; tidak ada token/rahasia di repo; `Dockerfile` menjalankan Streamlit |
| Dokumentasi & rilis | 4 | 25% | README tanpa isian template, AI disclosure terisi, rilis/tag `v1.0` |

Kelompok 2 orang: anggota yang merangkap Maintainer dinilai dengan rata-rata rubrik kedua perannya. Mahasiswa yang mengerjakan sendiri memegang ketiga peran.

### Aturan Kontribusi

- Anggota **tanpa commit sendiri** di wilayah perannya mendapat nilai peran 0.
- Kerjakan bertahap: commit sendiri yang hanya tersebar di kurang dari 3 hari mengurangi nilai peran 10 poin.
- Akun GitHub di `identitas.md` harus sama dengan akun yang dipakai untuk commit, karena kontribusi dihitung dari riwayat commit. Pastikan email commit terhubung ke akun GitHub (*Settings → Emails*).
- Baris `identitas.md` yang belum diisi nama dan NIM mengurangi 10 poin di tiap Sub-CPMK.

---

# Yellow Taxi Data Explorer — NYC TLC Q1 2025

Dashboard analitik interaktif untuk mengeksplorasi perjalanan NYC TLC Yellow Taxi periode Januari–Maret 2025. Aplikasi menggunakan Streamlit, DuckDB, Polars, Plotly, GeoPandas, dan data resmi NYC Taxi & Limousine Commission.

## Fitur dashboard

- KPI total perjalanan, rata-rata tarif, hari tersibuk, dan perubahan volume Januari–Maret.
- Filter borough, zona penjemputan, kategori pembayaran, tanggal, dan metrik.
- Tren harian, mingguan, bulanan, serta moving average 7 hari.
- Distribusi kategori pembayaran, box plot sampel, dan deteksi anomali IQR.
- Analisis borough dan zona serta peta choropleth taxi zones.
- Tabel detail dan unduhan CSV dengan batas maksimum 1.000 baris.

## Sumber data

- NYC TLC Trip Record Data: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
- Yellow Taxi Parquet: `https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-MM.parquet`
- Taxi Zone Lookup: https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
- Taxi Zones Shapefile: https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip

File mentah dan hasil olahan disimpan di `data/raw/` dan `data/processed/` dan tidak disimpan di GitHub. Saat aplikasi berjalan tanpa Parquet bersih, backend akan mengunduh data mentah dan membentuk `data/processed/trips_2025q1.parquet`. Shapefile diunduh dan diekstrak otomatis saat bagian peta dijalankan.

## Menjalankan Sumber data lokal

```powershell
$env:DATA_SOURCE="local"
streamlit run app.py
```

Jika Parquet bersih belum tersedia terotomatisasi backend mencoba menyiapkan data lokal melalui downloader dan pipeline cleaning proyek.

## Menjalankan Sumber data Hugging Face

```powershell
$env:DATA_SOURCE="huggingface"
$env:HF_PARQUET_PATH="hf://datasets/FarrelElian/trips_2025q1/trips_2025q1.parquet"
pip install huggingface_hub
streamlit run app.py
```

## Evaluasi baseline forecasting

Setelah file Parquet lokal tersedia:

```powershell
python scripts/evaluate_forecast.py --parquet data/processed/trips_2025q1.parquet
```

Hasil evaluasi disimpan ke `reports/forecast_evaluation.json`.

## Menjalankan dengan Docker

Dockerfile dipakai untuk menjalankan dashboard secara lokal dan membuktikan reprodusibilitas. 

Bangun image:

```powershell
docker build -t bigdata-dashboard .
```

Jalankan lokal. Streamlit mendengarkan port `8501`:

```powershell
docker run --rm -p 8501:8501 bigdata-dashboard
```

Buka `http://localhost:8501`. Jika `data/processed/trips_2025q1.parquet` belum ada, container akan mengunduh dan membersihkan data terlebih dahulu. Untuk memakai dataset HuggingFace di dalam container:

```powershell
docker run --rm -p 8501:8501 -e DATA_SOURCE=huggingface -e HF_PARQUET_PATH=hf://datasets/FarrelElian/trips_2025q1/trips_2025q1.parquet bigdata-dashboard
```

## Deployment — Streamlit Community Cloud
 
Aplikasi dideploy ke **Streamlit Community Cloud** langsung dari branch `main` repository ini: https://nyc-taxi-abd.streamlit.app
 
Pengaturan yang digunakan:
 
- Repository: `fatimatus101/tugas2-abd-2026`, branch `main`, main file `app.py`
- Python version: 3.12 (sama dengan CI dan Dockerfile)
- Paket Python: `requirements.txt`
- Secrets (diisi di **Manage app → Settings → Secrets**, tidak disimpan di repository):
 
```toml
DATA_SOURCE = "huggingface"
HF_PARQUET_PATH = "hf://datasets/FarrelElian/trips_2025q1/trips_2025q1.parquet"
```
 
### Menjaga dashboard tetap aktif
 
Aplikasi Streamlit Community Cloud tidur jika tidak dikunjungi sekitar 12 jam. Workflow `.github/workflows/jaga_app_aktif.yml` membuka dashboard secara berkala (setiap 6 jam) memakai variabel repository `STREAMLIT_URL` (**Settings → Secrets and variables → Actions → Variables**). Jadwal GitHub Actions dapat tertunda, sehingga mekanisme ini bersifat *best-effort*.

## Struktur inti repository

```text
.
├── .github/workflows/
│   ├── lint_check.yml
│   └── render_keepalive.yml
├── data/
│   ├── raw/                 # dataset mentah; tidak di-commit
│   └── processed/           # Parquet bersih; tidak di-commit
├── docs/architecture.md
├── reports/
├── src/
│   ├── cleaning/clean.py
│   ├── download_data.py
│   └── queries.py
├── app.py
├── Dockerfile
├── render.yaml
└── requirements.txt
```

## Informasi kelompok dan pengumpulan

- Repository: [https://github.com/fatimatus101/tugas2-abd-2026](https://github.com/fatimatus101/tugas2-abd-2026)
- Live Dashboard: [https://nyc-taxi-abd.streamlit.app](https://nyc-taxi-abd.streamlit.app)
- Video demo (3–5 menit): isi tautan setelah video dibuat.
- Identitas dan kontribusi anggota: lihat `identitas.md`.

## Pernyataan Penggunaan AI (AI Disclosure Statement)

Wajib diisi oleh seluruh kelompok:
- **Apakah menggunakan AI (ChatGPT / Claude / GitHub Copilot / LLM lain):** Ya 
- **Jika Ya, sebutkan alat yang digunakan:** Claude, Gemini
- **Komponen mana yang dibantu AI:** 
    - Claude: Panduan perintah Git dan pengecekan lewat terminal (menjalankan `pytest`, `ruff`, instalasi `requirements.txt` di virtual environment, serta `docker build`/`docker run`), panduan pengaturan branch protection dan alur pull request, pengecekan isi `requirements.txt` dan `Dockerfile`, panduan deploy ke Streamlit Community Cloud dan pengaturan workflow "Jaga Dashboard Tetap Aktif".
    - Gemini: Penyesuaian versi dependency di `requirements.txt`, penyusunan deskripsi Pull Request, panduan alur Git/branching, troubleshooting Docker, serta bantuan debugging kode Python/Streamlit dan query DuckDB/Polars.
- **Komitmen Tim:** Seluruh anggota tim memahami sepenuhnya kode yang diserahkan dan bertanggung jawab penuh atas integritas serta fungsionalitas aplikasi saat evaluasi/presentasi.

