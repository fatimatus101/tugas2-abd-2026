"""Lapisan kueri (backend) dashboard NYC Yellow Taxi Jan-Mar 2025"""

from __future__ import annotations

import os
import re
import time
from datetime import date
from pathlib import Path

import duckdb
import polars as pl

from src.cleaning.clean import PATH_BERSIH, RAW_DIR, bersihkan
from src.db_config import konfigurasi_duckdb

KOLOM_GRUP = {"wilayah", "borough", "kategori"}
KOLOM_METRIK = {"nilai_metrik", "durasi_menit", "trip_distance", "total_amount", "tip_amount"}
INTERVAL_VALID = {"hour", "day", "week", "month"}


# Konfigurasi sumber data -----------------------------------------------------

def get_data_source() -> str:
    """Ambil sumber data dari environment setiap kali koneksi dibuat."""
    source = os.getenv("DATA_SOURCE", "local").strip().lower()
    if source not in {"local", "huggingface"}:
        raise ValueError(
            f"DATA_SOURCE tidak valid: {source!r}. Gunakan 'local' atau 'huggingface'."
        )
    return source


def _huggingface_file() -> Path:
    """Unduh/cache Parquet dari HF dan kembalikan path lokal untuk DuckDB."""
    hf_path = os.getenv("HF_PARQUET_PATH", "").strip()
    if not hf_path:
        raise ValueError(
            "DATA_SOURCE='huggingface' tetapi HF_PARQUET_PATH belum diisi. "
            "Contoh: hf://datasets/OWNER/REPO/nama_file.parquet"
        )

    # Format yang didukung: hf://datasets/OWNER/REPO/path/file.parquet
    match = re.fullmatch(r"hf://datasets/([^/]+)/([^/]+)/(.+)", hf_path)
    if match:
        repo_id, filename = f"{match.group(1)}/{match.group(2)}", match.group(3)
        try:
            from huggingface_hub import hf_hub_download
        except ImportError as exc:
            raise ImportError(
                "Sumber Hugging Face memerlukan paket huggingface_hub. "
                "Pasang dengan: pip install huggingface_hub"
            ) from exc
        cached = hf_hub_download(
            repo_id=repo_id, filename=filename, repo_type="dataset"
        )
        return Path(cached)

    # Juga izinkan URL resolve langsung, yang dapat dibaca DuckDB httpfs.
    if hf_path.startswith(("https://", "http://")):
        return Path(hf_path)
    raise ValueError(
        "Format HF_PARQUET_PATH tidak dikenali. Gunakan "
        "hf://datasets/OWNER/REPO/nama_file.parquet atau URL HTTPS file."
    )


# Persiapan data lokal

def siapkan_data(path: Path = PATH_BERSIH) -> Path:
    """Pastikan Parquet bersih lokal tersedia; tidak dijalankan untuk sumber HF."""
    if get_data_source() == "huggingface":
        raise RuntimeError(
            "siapkan_data() hanya untuk sumber lokal; buat_koneksi() menangani HF."
        )

    path = Path(path)
    if path.exists():
        return path

    file_wajib = [
        "yellow_tripdata_2025-01.parquet",
        "yellow_tripdata_2025-02.parquet",
        "yellow_tripdata_2025-03.parquet",
        "taxi_zone_lookup.csv",
    ]
    if not all((RAW_DIR / nama).exists() for nama in file_wajib):
        from src import download_data as dl
        dl.download_all()

    bersihkan(RAW_DIR, path)
    if not path.exists():
        raise FileNotFoundError(f"Proses cleaning selesai tetapi file tidak ditemukan: {path}")
    return path


# Koneksi

def buat_koneksi(path: Path | None = None) -> duckdb.DuckDBPyConnection:
    """Buat view DuckDB `transaksi` dari Parquet lokal atau dataset Hugging Face."""
    source_type = get_data_source()
    if source_type == "huggingface":
        source_path = _huggingface_file()
    else:
        source_path = siapkan_data(Path(path) if path is not None else PATH_BERSIH)

    # Path lokal hasil cache HF maupun lokal di-escape agar aman pada SQL literal.
    source = str(source_path).replace("\\", "/").replace("'", "''")
    con = duckdb.connect()
    try:
        konfigurasi_duckdb(con)
        con.execute(
            f"CREATE OR REPLACE VIEW transaksi AS "
            f"SELECT * FROM read_parquet('{source}', union_by_name = true)"
        )
    except Exception:
        con.close()
        raise
    return con


def _execute_to_polars(con: duckdb.DuckDBPyConnection, sql: str, params: list | None = None) -> pl.DataFrame:
    """Jalankan SQL dan kembalikan Polars DataFrame.
    cursor() = koneksi turunan yang aman dipakai di thread berbeda (tiap sesi Streamlit = 1 thread)."""
    cur = con.cursor()
    try:
        return cur.sql(sql, params=params or None).pl()
    finally:
        cur.close()


# Filter sebagai klausa WHERE berparameter
def bangun_filter(borough=None, wilayah=None, kategori=None,
                  tgl_awal: date | None = None, tgl_akhir: date | None = None) -> tuple[str, list]:
    """Mengubah pilihan sidebar menjadi (klausa WHERE, daftar parameter).
    Contoh: bangun_filter(borough=("Manhattan",)) -> ("WHERE borough IN (?)", ["Manhattan"])"""
    syarat, params = [], []
    for kolom, nilai in (("borough", borough), ("wilayah", wilayah), ("kategori", kategori)):
        if nilai:
            syarat.append(f"{kolom} IN ({', '.join('?' * len(nilai))})")
            params += list(nilai)
    if tgl_awal:
        syarat.append("tanggal >= ?")
        params.append(tgl_awal)
    if tgl_akhir:
        syarat.append("tanggal <= ?")
        params.append(tgl_akhir)
    where = ("WHERE " + " AND ".join(syarat)) if syarat else ""
    return where, params


# Kueri dashboard (DuckDB)
def opsi_filter(con) -> dict:
    """Isi pilihan widget sidebar: borough, wilayah (zona), kategori (jenis pembayaran), tanggal min/max."""
    return _execute_to_polars(con, """
        SELECT list(DISTINCT borough ORDER BY borough)           AS borough,
               list(DISTINCT wilayah ORDER BY wilayah)         AS wilayah,
               list(DISTINCT kategori ORDER BY kategori)        AS kategori,
               min(tanggal) AS tgl_min, max(tanggal) AS tgl_max
        FROM transaksi
        WHERE borough IS NOT NULL
    """).row(0, named=True)


def query_kpi(con, where: str, params: list) -> dict:
    """Angka untuk kartu KPI."""
    return _execute_to_polars(con, f"""
        SELECT count(*)            AS total_transaksi,
               avg(nilai_metrik)   AS rata_rata_metrik,
               sum(total_amount)   AS total_pendapatan,
               avg(durasi_menit)   AS rata_durasi,
               avg(trip_distance)  AS rata_jarak,
               avg(CASE WHEN cbd_congestion_fee > 0 THEN 1.0 ELSE 0.0 END) * 100 AS persen_kena_cbd
        FROM transaksi {where}
    """, params).row(0, named=True)


def query_agregasi_temporal(con, where: str, params: list, interval: str = "day",
                            metric_col: str = "nilai_metrik") -> pl.DataFrame:
    """Agregasi waktu (jam/hari/minggu/bulan): volume perjalanan + rata-rata & total metrik terpilih."""
    if interval not in INTERVAL_VALID or metric_col not in KOLOM_METRIK:
        raise ValueError("interval / metric_col tidak dikenal")
    return _execute_to_polars(con, f"""
        SELECT date_trunc('{interval}', "timestamp") AS periode_waktu,
               count(*)                       AS volume,
               round(avg({metric_col}), 2)    AS rata_nilai,
               round(sum({metric_col}), 2)    AS total_nilai
        FROM transaksi {where}
        GROUP BY 1 ORDER BY 1
    """, params)


def query_ringkasan_wilayah(con, where: str, params: list, level: str = "borough",
                            limit: int = 50) -> pl.DataFrame:
    """Ringkasan per wilayah. level = 'borough' atau 'wilayah' (zona taksi)."""
    if level not in {"borough", "wilayah"}:
        raise ValueError("level harus 'borough' atau 'wilayah'")
    return _execute_to_polars(con, f"""
        SELECT {level},
               count(*)                     AS total_transaksi,
               round(avg(nilai_metrik), 2)  AS rata_rata_metrik,
               round(min(nilai_metrik), 2)  AS nilai_minimum,
               round(max(nilai_metrik), 2)  AS nilai_maksimum,
               round(sum(total_amount), 2)  AS total_pendapatan
        FROM transaksi {where}
        GROUP BY 1 ORDER BY total_transaksi DESC
        LIMIT {int(limit)}
    """, params)


def query_distribusi_kategori(con, where: str, params: list) -> pl.DataFrame:
    """Sebaran per kategori (jenis pembayaran) + persentase kontribusi (window function)."""
    return _execute_to_polars(con, f"""
        SELECT kategori,
               count(*) AS jumlah_item,
               round(count(*) * 100.0 / sum(count(*)) OVER (), 2) AS persentase_kontribusi,
               round(avg(nilai_metrik), 2) AS rata_rata
        FROM transaksi {where}
        GROUP BY 1 ORDER BY jumlah_item DESC
    """, params)


def query_top_n(con, where: str, params: list, group_col: str = "wilayah",
                metric_col: str = "nilai_metrik", n: int = 10) -> pl.DataFrame:
    """Top-N grup (misal zona tersibuk) berdasarkan jumlah perjalanan."""
    if group_col not in KOLOM_GRUP or metric_col not in KOLOM_METRIK:
        raise ValueError("group_col / metric_col tidak dikenal")
    return _execute_to_polars(con, f"""
        SELECT {group_col},
               count(*) AS total_frekuensi,
               round(sum({metric_col}), 2) AS akumulasi_metrik,
               round(avg({metric_col}), 2) AS rata_rata_metrik
        FROM transaksi {where}
        GROUP BY 1 ORDER BY total_frekuensi DESC
        LIMIT {int(n)}
    """, params)


def query_pola_jam(con, where: str, params: list) -> pl.DataFrame:
    """Volume perjalanan per hari-dalam-minggu (1=Senin) x jam, untuk heatmap."""
    return _execute_to_polars(con, f"""
        SELECT isodow("timestamp") AS hari, hour("timestamp") AS jam, count(*) AS volume
        FROM transaksi {where}
        GROUP BY 1, 2 ORDER BY 1, 2
    """, params)


def query_cbd_harian(con, where: str, params: list) -> pl.DataFrame:
    """Persentase perjalanan harian yang dikenai biaya congestion pricing (cbd_congestion_fee)."""
    return _execute_to_polars(con, f"""
        SELECT tanggal, count(*) AS volume,
               round(avg(CASE WHEN cbd_congestion_fee > 0 THEN 1.0 ELSE 0.0 END) * 100, 2) AS persen_kena_cbd
        FROM transaksi {where}
        GROUP BY 1 ORDER BY 1
    """, params)


def query_hari_tersibuk(con, where: str, params: list) -> dict:
    """Tanggal dengan jumlah perjalanan terbanyak (rekor volume) untuk kartu KPI."""
    df = _execute_to_polars(con, f"""
        SELECT tanggal, count(*) AS volume
        FROM transaksi {where}
        GROUP BY 1 ORDER BY volume DESC
        LIMIT 1
    """, params)
    return df.row(0, named=True) if df.height else {"tanggal": None, "volume": 0}


def query_bulanan(con, where: str, params: list) -> pl.DataFrame:
    """Volume perjalanan per bulan + perubahan (%) dari bulan sebelumnya.
    Window function LAG() mengambil nilai baris sebelumnya."""
    return _execute_to_polars(con, f"""
        SELECT bulan, volume, rata_nilai,
               round((volume - lag(volume) OVER (ORDER BY bulan)) * 100.0
                     / lag(volume) OVER (ORDER BY bulan), 2) AS persen_perubahan
        FROM (
            SELECT date_trunc('month', tanggal) AS bulan,
                   count(*) AS volume, round(avg(nilai_metrik), 2) AS rata_nilai
            FROM transaksi {where}
            GROUP BY 1
        )
        ORDER BY bulan
    """, params)


def perubahan_akhir_vs_awal(df_bulanan: pl.DataFrame) -> float | None:
    """Perubahan (%) bulan terakhir terhadap bulan pertama, misal Maret vs Januari."""
    if df_bulanan.height < 2:
        return None
    awal, akhir = df_bulanan["volume"][0], df_bulanan["volume"][-1]
    return (akhir - awal) * 100 / awal


def query_running_total(con, where: str, params: list) -> pl.DataFrame:
    """Volume harian + total berjalan (kumulatif).
    Window function SUM() OVER (ORDER BY ...) menjumlahkan dari hari pertama s.d. hari itu."""
    return _execute_to_polars(con, f"""
        SELECT tanggal, volume,
               CAST(sum(volume) OVER (ORDER BY tanggal) AS BIGINT) AS total_berjalan
        FROM (SELECT tanggal, count(*) AS volume FROM transaksi {where} GROUP BY 1)
        ORDER BY tanggal
    """, params)


def query_per_id_zona(con, where: str, params: list) -> pl.DataFrame:
    """Jumlah perjalanan & rata-rata tarif per ID zona jemput."""
    return _execute_to_polars(con, f"""
        SELECT PULocationID, any_value(wilayah) AS wilayah, any_value(borough) AS borough,
               count(*) AS total_transaksi, round(avg(nilai_metrik), 2) AS rata_rata_metrik
        FROM transaksi {where}
        GROUP BY 1 ORDER BY total_transaksi DESC
    """, params)


def query_sampel_acak(con, where: str, params: list, n: int = 20000) -> pl.DataFrame:
    """Sampel acak kecil untuk box plot distribusi (box plot butuh nilai per baris)."""
    # Filter dulu di subquery, baru diambil sampelnya (USING SAMPLE dijalankan sebelum WHERE)
    return _execute_to_polars(con, f"""
        SELECT * FROM (
            SELECT kategori, borough, nilai_metrik, durasi_menit, trip_distance
            FROM transaksi {where}
        ) USING SAMPLE {int(n)} ROWS
    """, params)


def query_sampel(con, where: str, params: list, limit: int = 1000) -> pl.DataFrame:
    """Cuplikan perjalanan dengan total tagihan terbesar, untuk tab tabel data."""
    return _execute_to_polars(con, f"""
        SELECT "timestamp", wilayah, borough, kategori, nilai_metrik, durasi_menit,
               trip_distance, tip_amount, total_amount, cbd_congestion_fee
        FROM transaksi {where}
        ORDER BY total_amount DESC
        LIMIT {int(limit)}
    """, params)


def profil_data(con) -> pl.DataFrame:
    """SUMMARIZE: profil semua kolom (min, max, rata-rata, null, dst.)."""
    return _execute_to_polars(con, "SUMMARIZE transaksi")


# Transformasi Polars (pada hasil kueri yang sudah kecil)
def hitung_moving_average_polars(df: pl.DataFrame, col_name: str = "volume", window_size: int = 7) -> pl.DataFrame:
    """Rata-rata bergerak, misal 7 hari. df harus sudah urut waktu. Kolom baru: ma_7d."""
    return df.with_columns(pl.col(col_name).rolling_mean(window_size=window_size).round(2).alias(f"ma_{window_size}d"))


def deteksi_anomali_iqr_polars(df: pl.DataFrame, col_name: str = "volume", multiplier: float = 1.5) -> pl.DataFrame:
    """Kolom baru is_outlier = True jika nilai di luar [Q1 - k*IQR, Q3 + k*IQR]."""
    q1, q3 = df[col_name].quantile(0.25), df[col_name].quantile(0.75)
    iqr = q3 - q1
    return df.with_columns(
        ((pl.col(col_name) < q1 - multiplier * iqr) | (pl.col(col_name) > q3 + multiplier * iqr)).alias("is_outlier")
    )


def pivot_heatmap(df_pola_jam: pl.DataFrame) -> pl.DataFrame:
    """Pivot hasil query_pola_jam (format panjang) menjadi matriks hari x jam."""
    return df_pola_jam.pivot(on="jam", index="hari", values="volume").sort("hari")


def ukur(fungsi, *args, **kwargs):
    """Menjalankan fungsi dan mengembalikan (hasil, detik) untuk laporan performa."""
    t0 = time.perf_counter()
    hasil = fungsi(*args, **kwargs)
    return hasil, time.perf_counter() - t0