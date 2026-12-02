"""Lapisan kueri (backend) dashboard NYC Yellow Taxi Jan-Mar 2025"""

from __future__ import annotations

import time
from datetime import date
from pathlib import Path

import duckdb
import polars as pl

from src.cleaning.clean import PATH_BERSIH, RAW_DIR, bersihkan

DIMENSI_VALID = {"borough", "metode_bayar", "zona_jemput"}
GRANULARITAS_VALID = {"hour", "day", "week", "month"}


# Persiapan data 
def siapkan_data(path: Path = PATH_BERSIH) -> Path:
    """Pastikan file Parquet bersih ada. Jika belum: unduh data mentah lalu bersihkan."""
    path = Path(path)
    if path.exists():
        return path
    if not list(RAW_DIR.glob("yellow_tripdata_*.parquet")):
        from src.ingestion import download_data as dl

        RAW_DIR.mkdir(parents=True, exist_ok=True)
        file_unduh = [f"trip-data/yellow_tripdata_{b}.parquet" for b in dl.DEFAULT_MONTHS]
        file_unduh.append("misc/taxi_zone_lookup.csv")
        for f in file_unduh:
            url = f"{dl.BASE_URL}/{f}"
            dl.download(url, RAW_DIR / Path(f).name, dl.remote_size(url))
    bersihkan(RAW_DIR, path)
    return path


# Koneksi
def buat_koneksi(path: Path = PATH_BERSIH) -> duckdb.DuckDBPyConnection:
    """Koneksi DuckDB in-memory dengan VIEW `transaksi` di atas Parquet bersih."""
    siapkan_data(path)
    con = duckdb.connect()
    con.execute(f"""
        CREATE OR REPLACE VIEW transaksi AS
        SELECT *,
               CASE WHEN tarif > 0 THEN tip / tarif * 100 END AS tip_persen
        FROM read_parquet('{Path(path).as_posix()}')
    """)
    return con


def _jalankan(con: duckdb.DuckDBPyConnection, sql: str, params: list | None = None) -> pl.DataFrame:
    """Jalankan SQL dan kembalikan Polars DataFrame.
    cursor() = koneksi turunan yang aman dipakai di thread berbeda (tiap sesi Streamlit = 1 thread)."""
    cur = con.cursor()
    try:
        return cur.sql(sql, params=params or None).pl()
    finally:
        cur.close()


# Filter sebagai klausa WHERE berparameter
def bangun_filter(borough=None, metode_bayar=None, tgl_awal: date | None = None,
                  tgl_akhir: date | None = None) -> tuple[str, list]:
    """Mengubah pilihan sidebar menjadi (klausa WHERE, daftar parameter)."""
    syarat, params = [], []
    if borough:
        syarat.append(f"borough IN ({', '.join('?' * len(borough))})")
        params += list(borough)
    if metode_bayar:
        syarat.append(f"metode_bayar IN ({', '.join('?' * len(metode_bayar))})")
        params += list(metode_bayar)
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
    """Isi pilihan widget sidebar: daftar borough, metode bayar, tanggal min/max."""
    return _jalankan(con, """
        SELECT list(DISTINCT borough ORDER BY borough)           AS borough,
               list(DISTINCT metode_bayar ORDER BY metode_bayar) AS metode_bayar,
               min(tanggal) AS tgl_min, max(tanggal) AS tgl_max
        FROM transaksi
        WHERE borough IS NOT NULL
    """).row(0, named=True)


def query_kpi(con, where: str, params: list) -> dict:
    """Angka untuk kartu KPI."""
    return _jalankan(con, f"""
        SELECT count(*)                  AS jumlah_perjalanan,
               sum(total)                AS total_pendapatan,
               avg(tarif)                AS rata_tarif,
               avg(jarak_mil)            AS rata_jarak,
               avg(durasi_menit)         AS rata_durasi,
               avg(tip_persen) FILTER (WHERE metode_bayar = 'Kartu kredit') AS rata_tip_persen,
               avg(CASE WHEN biaya_cbd > 0 THEN 1.0 ELSE 0.0 END) * 100    AS persen_kena_cbd
        FROM transaksi {where}
    """, params).row(0, named=True)


def query_tren(con, where: str, params: list, granularitas: str = "day") -> pl.DataFrame:
    """Jumlah perjalanan & pendapatan per periode (jam/hari/minggu/bulan)."""
    if granularitas not in GRANULARITAS_VALID:
        raise ValueError(f"granularitas harus salah satu dari {GRANULARITAS_VALID}")
    return _jalankan(con, f"""
        SELECT date_trunc('{granularitas}', waktu_jemput) AS periode,
               count(*)   AS jumlah_perjalanan,
               sum(total) AS pendapatan,
               avg(tarif) AS rata_tarif
        FROM transaksi {where}
        GROUP BY 1 ORDER BY 1
    """, params)


def query_per_dimensi(con, where: str, params: list, dimensi: str, limit: int = 50) -> pl.DataFrame:
    """Ringkasan per borough / metode bayar / zona jemput."""
    if dimensi not in DIMENSI_VALID:
        raise ValueError(f"dimensi harus salah satu dari {DIMENSI_VALID}")
    return _jalankan(con, f"""
        SELECT {dimensi},
               count(*)                    AS jumlah_perjalanan,
               sum(total)                  AS pendapatan,
               round(avg(tarif), 2)        AS rata_tarif,
               round(avg(jarak_mil), 2)    AS rata_jarak,
               round(avg(durasi_menit), 1) AS rata_durasi
        FROM transaksi {where}
        GROUP BY 1 ORDER BY jumlah_perjalanan DESC
        LIMIT {int(limit)}
    """, params)


def query_pola_jam(con, where: str, params: list) -> pl.DataFrame:
    """Jumlah perjalanan per hari-dalam-minggu (1=Senin) x jam, untuk heatmap."""
    return _jalankan(con, f"""
        SELECT isodow(waktu_jemput) AS hari, hour(waktu_jemput) AS jam,
               count(*) AS jumlah_perjalanan
        FROM transaksi {where}
        GROUP BY 1, 2 ORDER BY 1, 2
    """, params)


def query_rute_teratas(con, where: str, params: list, n: int = 10) -> pl.DataFrame:
    """Pasangan zona jemput -> zona antar yang paling sering."""
    return _jalankan(con, f"""
        SELECT zona_jemput, zona_antar, count(*) AS jumlah_perjalanan,
               round(avg(tarif), 2) AS rata_tarif
        FROM transaksi {where}
        GROUP BY 1, 2 ORDER BY jumlah_perjalanan DESC
        LIMIT {int(n)}
    """, params)


def query_cbd_harian(con, where: str, params: list) -> pl.DataFrame:
    """Persentase perjalanan harian yang dikenai biaya congestion pricing (cbd_congestion_fee)."""
    return _jalankan(con, f"""
        SELECT tanggal,
               count(*) AS jumlah_perjalanan,
               round(avg(CASE WHEN biaya_cbd > 0 THEN 1.0 ELSE 0.0 END) * 100, 2) AS persen_kena_cbd
        FROM transaksi {where}
        GROUP BY 1 ORDER BY 1
    """, params)


def query_hari_tersibuk(con, where: str, params: list) -> dict:
    """Tanggal dengan jumlah perjalanan terbanyak (rekor volume) untuk kartu KPI."""
    df = _jalankan(con, f"""
        SELECT tanggal, count(*) AS jumlah_perjalanan
        FROM transaksi {where}
        GROUP BY 1 ORDER BY jumlah_perjalanan DESC
        LIMIT 1
    """, params)
    return df.row(0, named=True) if df.height else {"tanggal": None, "jumlah_perjalanan": 0}


def query_bulanan(con, where: str, params: list) -> pl.DataFrame:
    """Jumlah perjalanan per bulan + perubahan (%) dari bulan sebelumnya.
    Window function LAG() mengambil nilai baris sebelumnya."""
    return _jalankan(con, f"""
        SELECT bulan, jumlah_perjalanan, rata_tarif,
               round((jumlah_perjalanan - lag(jumlah_perjalanan) OVER (ORDER BY bulan))
                     * 100.0 / lag(jumlah_perjalanan) OVER (ORDER BY bulan), 2) AS perubahan_persen
        FROM (
            SELECT date_trunc('month', tanggal) AS bulan,
                   count(*) AS jumlah_perjalanan, round(avg(tarif), 2) AS rata_tarif
            FROM transaksi {where}
            GROUP BY 1
        )
        ORDER BY bulan
    """, params)


def perubahan_akhir_vs_awal(df_bulanan: pl.DataFrame) -> float | None:
    """Perubahan (%) bulan terakhir terhadap bulan pertama, misal Maret vs Januari."""
    if df_bulanan.height < 2:
        return None
    awal, akhir = df_bulanan["jumlah_perjalanan"][0], df_bulanan["jumlah_perjalanan"][-1]
    return (akhir - awal) * 100 / awal


def query_total_berjalan(con, where: str, params: list) -> pl.DataFrame:
    """Jumlah perjalanan harian + total berjalan (kumulatif).
    Window function SUM() OVER (ORDER BY ...) menjumlahkan dari hari pertama s.d. hari itu."""
    return _jalankan(con, f"""
        SELECT tanggal, jumlah_perjalanan,
               CAST(sum(jumlah_perjalanan) OVER (ORDER BY tanggal) AS BIGINT) AS total_berjalan
        FROM (
            SELECT tanggal, count(*) AS jumlah_perjalanan
            FROM transaksi {where}
            GROUP BY 1
        )
        ORDER BY tanggal
    """, params)


def query_per_id_zona(con, where: str, params: list) -> pl.DataFrame:
    """Jumlah perjalanan & rata-rata tarif per ID zona jemput (untuk peta choropleth Phase 3)."""
    return _jalankan(con, f"""
        SELECT id_zona_jemput, any_value(zona_jemput) AS zona_jemput, any_value(borough) AS borough,
               count(*) AS jumlah_perjalanan, round(avg(tarif), 2) AS rata_tarif
        FROM transaksi {where}
        GROUP BY 1 ORDER BY jumlah_perjalanan DESC
    """, params)


def query_sampel_acak(con, where: str, params: list, n: int = 20000) -> pl.DataFrame:
    """Sampel acak kecil untuk box plot distribusi (box plot butuh nilai per baris)."""
    # Filter dulu di subquery, baru diambil sampelnya (USING SAMPLE dijalankan sebelum WHERE)
    return _jalankan(con, f"""
        SELECT * FROM (
            SELECT borough, metode_bayar, tarif, jarak_mil, durasi_menit
            FROM transaksi {where}
        ) USING SAMPLE {int(n)} ROWS
    """, params)


def query_sampel(con, where: str, params: list, limit: int = 1000) -> pl.DataFrame:
    """Cuplikan perjalanan dengan total tagihan terbesar, untuk tab tabel data."""
    return _jalankan(con, f"""
        SELECT waktu_jemput, zona_jemput, zona_antar, borough, metode_bayar,
               jarak_mil, durasi_menit, tarif, tip, total, biaya_cbd
        FROM transaksi {where}
        ORDER BY total DESC
        LIMIT {int(limit)}
    """, params)


def profil_data(con) -> pl.DataFrame:
    """SUMMARIZE: statistik ringkas semua kolom (min, max, rata-rata, null, dst.)."""
    return _jalankan(con, "SUMMARIZE transaksi")


# Transformasi Polars (pada hasil kueri yang sudah kecil)
def tambah_moving_average(df: pl.DataFrame, kolom: str = "jumlah_perjalanan", window: int = 7) -> pl.DataFrame:
    """Rata-rata bergerak, misal 7 hari. df harus sudah urut waktu."""
    return df.with_columns(pl.col(kolom).rolling_mean(window_size=window).alias(f"ma_{window}"))


def tandai_anomali_iqr(df: pl.DataFrame, kolom: str = "jumlah_perjalanan", k: float = 1.5) -> pl.DataFrame:
    """Tambah kolom is_anomali = True jika nilai di luar [Q1 - k*IQR, Q3 + k*IQR]."""
    q1, q3 = df[kolom].quantile(0.25), df[kolom].quantile(0.75)
    iqr = q3 - q1
    return df.with_columns(
        ((pl.col(kolom) < q1 - k * iqr) | (pl.col(kolom) > q3 + k * iqr)).alias("is_anomali")
    )


def pivot_heatmap(df_pola_jam: pl.DataFrame) -> pl.DataFrame:
    """Ubah hasil query_pola_jam (format panjang) menjadi matriks hari x jam."""
    return df_pola_jam.pivot(on="jam", index="hari", values="jumlah_perjalanan").sort("hari")


def ukur(fungsi, *args, **kwargs):
    """Menjalankan fungsi dan mengembalikan (hasil, detik) untuk laporan performa."""
    t0 = time.perf_counter()
    hasil = fungsi(*args, **kwargs)
    return hasil, time.perf_counter() - t0