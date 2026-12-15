"""Pembersihan data NYC Yellow Taxi (Jan-Mar 2025) dengan DuckDB.

Input : data/raw/yellow_tripdata_2025-*.parquet + data/raw/taxi_zone_lookup.csv
Output: data/processed/trips_2025q1.parquet   (data bersih)
        reports/cleaning_report.json          (jumlah baris yang dibuang per aturan)

Jalankan dari root repo:
    python -m src.cleaning.clean
"""

import json
from pathlib import Path

import duckdb

from src.db_config import konfigurasi_duckdb

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PATH_BERSIH = ROOT / "data" / "processed" / "trips_2025q1.parquet"
PATH_LAPORAN = ROOT / "reports" / "cleaning_report.json"

TGL_AWAL = "2025-01-01"
TGL_AKHIR = "2025-04-01"  # eksklusif

# Aturan pembersihan: nama aturan -> kondisi baris yang DIPERTAHANKAN.
ATURAN = {
    "waktu_di_luar_jan_mar_2025": f"timestamp >= TIMESTAMP '{TGL_AWAL}' AND timestamp < TIMESTAMP '{TGL_AKHIR}'",
    "durasi_bukan_1_sd_180_menit": "durasi_detik BETWEEN 60 AND 10800",
    "jarak_bukan_0_sd_100_mil": "trip_distance  > 0 AND trip_distance  < 100",
    "tarif_bukan_0_sd_500_usd": "nilai_metrik > 0 AND nilai_metrik < 500",
}

KATEGORI = """
    CASE payment_type
        WHEN 0 THEN 'Flex Fare' WHEN 1 THEN 'Kartu kredit' WHEN 2 THEN 'Tunai'
        WHEN 3 THEN 'Tanpa biaya' WHEN 4 THEN 'Sengketa' WHEN 5 THEN 'Tidak diketahui'
        WHEN 6 THEN 'Dibatalkan' ELSE 'Lainnya' END
"""


KOLOM_WAJIB = ("timestamp", "PULocationID", "DOLocationID", "payment_type", "trip_distance", "nilai_metrik")
KOLOM_DEDUP = ('"timestamp"', "PULocationID", "DOLocationID", "payment_type", "passenger_count", "trip_distance", "nilai_metrik", "total_amount", "tip_amount")


def ringkasan_kualitas(con, nama_view: str = "mentah") -> dict:
    """Hitung null kolom wajib dan duplikat identitas perjalanan."""
    if not nama_view.replace("_", "").isalnum():
        raise ValueError("Nama view tidak valid.")
    null_counts = {
        kolom: con.execute(f'SELECT count(*) FROM "{nama_view}" WHERE "{kolom}" IS NULL').fetchone()[0]
        for kolom in KOLOM_WAJIB
    }
    partition = ", ".join(KOLOM_DEDUP)
    total, unik = con.execute(
        f'SELECT (SELECT count(*) FROM "{nama_view}"), '
        f'(SELECT count(*) FROM (SELECT DISTINCT {partition} FROM "{nama_view}"))'
    ).fetchone()
    null_rows = con.execute(
        f'SELECT count(*) FROM "{nama_view}" WHERE ' + " OR ".join(f'"{c}" IS NULL' for c in KOLOM_WAJIB)
    ).fetchone()[0]
    return {"null_per_kolom_wajib": null_counts, "baris_dengan_null_wajib": null_rows,
            "duplikat_identitas_perjalanan": total - unik}


def bersihkan(raw_dir: Path = RAW_DIR, path_out: Path = PATH_BERSIH) -> dict:
    """Membaca Parquet mentah, membuang baris tidak wajar, lalu menulis Parquet bersih."""
    pola = (Path(raw_dir) / "yellow_tripdata_*.parquet").as_posix()
    zona = (Path(raw_dir) / "taxi_zone_lookup.csv").as_posix()
    con = duckdb.connect()
    konfigurasi_duckdb(con)

    # View data mentah: ganti nama kolom + hitung durasi 
    con.execute(f"""
        CREATE VIEW mentah AS
        SELECT
            tpep_pickup_datetime AS "timestamp",
            date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) AS durasi_detik,
            PULocationID,
            DOLocationID,
            payment_type,
            passenger_count,
            trip_distance,
            fare_amount AS nilai_metrik,
            tip_amount,
            total_amount,
            cbd_congestion_fee 
        FROM read_parquet('{pola}', union_by_name = true)
    """)

    #  berapa baris yang gagal di tiap aturan (satu baris bisa gagal di >1 aturan)
    n_mentah = con.execute("SELECT count(*) FROM mentah").fetchone()[0]
    kualitas = ringkasan_kualitas(con)
    laporan = {"baris_mentah": n_mentah, "kualitas_data": kualitas, "baris_gagal_per_aturan": {}}
    for nama, syarat in ATURAN.items():
        n_gagal = con.execute(f"SELECT count(*) FROM mentah WHERE NOT ({syarat}) OR ({syarat}) IS NULL").fetchone()[0]
        laporan["baris_gagal_per_aturan"][nama] = {"jumlah": n_gagal, "persen": round(100 * n_gagal / n_mentah, 2)}

    # Tulis data bersih (urut waktu agar filter tanggal bisa melompati row group)
    semua_syarat = " AND ".join(f"({s})" for s in ATURAN.values())
    Path(path_out).parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"""
        COPY (
            SELECT
                m."timestamp",
                CAST(m."timestamp" AS DATE)   AS tanggal,
                z.Zone                        AS wilayah,
                z.Borough                     AS borough,
                {KATEGORI}                    AS kategori,
                m.nilai_metrik,
                m.durasi_detik / 60.0         AS durasi_menit,
                m.trip_distance,
                m.total_amount,
                m.tip_amount,
                m.passenger_count,
                m.PULocationID,               -- dipakai peta choropleth (cocok dengan shapefile)
                coalesce(m.cbd_congestion_fee, 0) AS cbd_congestion_fee
            FROM mentah m
            LEFT JOIN read_csv('{zona}') z ON m.PULocationID = z.LocationID

            WHERE {semua_syarat}
              AND m."timestamp" IS NOT NULL
              AND m.PULocationID IS NOT NULL
              AND m.DOLocationID IS NOT NULL
              AND m.payment_type IS NOT NULL
            QUALIFY row_number() OVER (
                PARTITION BY m."timestamp", m.PULocationID, m.DOLocationID,
                    m.payment_type, m.passenger_count, m.trip_distance,
                    m.nilai_metrik, m.total_amount, m.tip_amount
                ORDER BY m."timestamp"
            ) = 1
            ORDER BY m."timestamp"
        ) TO '{Path(path_out).as_posix()}' (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE 122880)
    """)

    n_bersih = con.execute(f"SELECT count(*) FROM read_parquet('{Path(path_out).as_posix()}')").fetchone()[0]
    laporan["baris_bersih"] = n_bersih
    laporan["baris_dibuang"] = n_mentah - n_bersih
    laporan["baris_dibuang_karena_null_wajib"] = kualitas["baris_dengan_null_wajib"]
    laporan["duplikat_terdeteksi"] = kualitas["duplikat_identitas_perjalanan"]
    laporan["persen_dibuang"] = round(100 * (n_mentah - n_bersih) / n_mentah, 2)
    laporan["ukuran_file_bersih_mb"] = round(Path(path_out).stat().st_size / 1e6, 1)
    con.close()

    PATH_LAPORAN.parent.mkdir(parents=True, exist_ok=True)
    PATH_LAPORAN.write_text(json.dumps(laporan, indent=2))
    return laporan


if __name__ == "__main__":
    print(json.dumps(bersihkan(), indent=2))