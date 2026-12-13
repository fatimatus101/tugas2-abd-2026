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

- **Live Dashboard (Streamlit Community Cloud):** `https://[nama-app].streamlit.app`
- **Dataset Olahan (HuggingFace Datasets):** `https://huggingface.co/datasets/FarrelElian/trips_2025q1/trips_2025q1.parquet`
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

1. [Isi insight 1]

---

## Etika Data dan UU PDP

Jelaskan apakah dataset memuat data pribadi (UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi), risiko yang mungkin muncul dari dashboard, dan cara tim melindunginya (misalnya anonimisasi, agregasi per wilayah, tidak menampilkan baris individu).

[Isi pembahasan etika data]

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

## Pernyataan Penggunaan AI (AI Disclosure Statement)

Wajib diisi oleh seluruh kelompok:
- **Apakah menggunakan AI (ChatGPT / Claude / GitHub Copilot / LLM lain)?** [Ya / Tidak]
- **Jika Ya, sebutkan alat yang digunakan:** [Sebutkan alat]
- **Komponen mana yang dibantu AI:** [Misal: saran kueri SQL window function, perbaikan CSS layout]
- **Komitmen Tim:** Seluruh anggota tim memahami sepenuhnya kode yang diserahkan dan bertanggung jawab penuh atas integritas serta fungsionalitas aplikasi saat evaluasi/presentasi.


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

File mentah dan hasil olahan disimpan di `data/raw/` dan `data/processed/`. File dataset tidak disimpan di GitHub. Saat aplikasi berjalan tanpa Parquet bersih, backend akan mengunduh data mentah dan membentuk `data/processed/trips_2025q1.parquet`. Shapefile diunduh dan diekstrak otomatis saat bagian peta dijalankan.

## Menjalankan secara lokal

Dari root repository:
Tahapan pertama :
```powershell
python -m pip install -r requirements.txt
python -m src.download_data
python -m src.cleaning.clean
python -m src.download_data --shapefile-only
streamlit run app.py
```
Tahapan Kedua :
> python -m venv venv
> .\venv\Scripts\Activate.ps1
> python -m pip install --upgrade pip
> pip install -r requirements.txt

> $env:DATA_SOURCE="huggingface"
> $env:HF_PARQUET_PATH="hf://datasets/FarrelElian/trips_2025q1/trips_2025q1.parquet"

> streamlit run app.py


Jika `data/processed/trips_2025q1.parquet` sudah tersedia dan valid, tidak perlu menjalankan ulang pengunduhan maupun pembersihan data.

Buka `http://localhost:8501`.

## Menjalankan dengan Docker

Bangun image:

```powershell
docker build -t nyc-yellow-taxi:render .
```

Jalankan lokal. Port container mengikuti default Render (`10000`), sedangkan port lokal tetap `7860`:

```powershell
docker run --rm -p 7860:10000 nyc-yellow-taxi:render
```

Buka `http://localhost:7860`. Untuk uji awal tanpa volume, jangan tambahkan `-v`; container akan mengunduh data ke filesystem container. Dockerfile menjalankan aplikasi sebagai user non-root `appuser` (UID 10001), dan direktori runtime `/app/data` serta `/app/reports` dimiliki user tersebut.

## Deployment — Render

Aplikasi dideploy sebagai **Render Web Service** menggunakan Dockerfile di root repository.

Pengaturan yang digunakan:

- Runtime: Docker
- Dockerfile path: `./Dockerfile`
- Docker context: `.`
- Instance plan: Free
- Health check path: `/_stcore/health`
- Port: `$PORT` (default Render `10000`)
- Auto deploy: aktif setelah perubahan pada branch deployment

Alternatif konfigurasi melalui Render Blueprint tersedia di `render.yaml`.

### Catatan penting Render Free

Render Free menggunakan 0.1 CPU dan 512 MB RAM. Service dapat spin down setelah 15 menit tanpa traffic masuk, dan request berikutnya memicu cold start. Filesystem default bersifat ephemeral; data hasil unduhan dapat hilang setelah restart atau redeploy. Karena itu aplikasi harus mampu mengunduh dan menyiapkan dataset kembali.

GitHub Actions disiapkan untuk mengirim request health-check berkala. Tambahkan repository secret bernama `RENDER_URL` yang berisi URL dasar service, misalnya `https://nama-service.onrender.com` (tanpa garis miring di akhir). Workflow berjalan setiap 14 menit agar memiliki sedikit margin terhadap batas idle 15 menit. Jadwal GitHub Actions dapat tertunda atau terlewat saat beban tinggi, sehingga mekanisme ini bersifat best-effort dan tidak menjamin service selalu aktif.

Satu service yang terus aktif selama sebulan memakai hampir seluruh kuota 750 free instance-hours per workspace. Pantau pemakaian pada dashboard Render. Jangan menganggap Render Free sebagai layanan production dengan uptime terjamin.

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

- Repository: isi URL repository GitHub kelompok.
- Live Dashboard: isi URL `https://<nama-service>.onrender.com` setelah deployment berhasil.
- Video demo (3–5 menit): isi tautan setelah video dibuat.
- Identitas dan kontribusi anggota: lihat `identitas.md`.

## Pernyataan penggunaan AI

Isi sesuai penggunaan aktual kelompok:
- Apakah menggunakan AI: [Ya/Tidak]
- Alat yang digunakan: [Isi]
- Komponen yang dibantu: [Isi]
- Seluruh anggota bertanggung jawab memahami kode dan hasil yang diserahkan.
