"""Pembersihan data NYC Yellow Taxi (Jan-Mar 2025) dengan DuckDB.

Input : data/raw/yellow_tripdata_2025-*.parquet + data/raw/taxi_zone_lookup.csv
Output: data/processed/trips_2025q1.parquet   (data bersih, kolom berbahasa Indonesia)
        reports/cleaning_report.json          (jumlah baris yang dibuang per aturan)

Jalankan dari root repo:
    python -m src.cleaning.clean
"""

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PATH_BERSIH = ROOT / "data" / "processed" / "trips_2025q1.parquet"
PATH_LAPORAN = ROOT / "reports" / "cleaning_report.json"

TGL_AWAL = "2025-01-01"
TGL_AKHIR = "2025-04-01"  # eksklusif

# Aturan pembersihan: nama aturan -> kondisi baris yang DIPERTAHANKAN.
# Ambang ini masih asumsi awal; lihat angka di cleaning_report.json untuk membenarkannya.
ATURAN = {
    "waktu_di_luar_jan_mar_2025": f"waktu_jemput >= TIMESTAMP '{TGL_AWAL}' AND waktu_jemput < TIMESTAMP '{TGL_AKHIR}'",
    "durasi_bukan_1_sd_180_menit": "durasi_detik BETWEEN 60 AND 10800",
    "jarak_bukan_0_sd_100_mil": "jarak_mil > 0 AND jarak_mil < 100",
    "tarif_bukan_0_sd_500_usd": "tarif > 0 AND tarif < 500",
}

METODE_BAYAR = """
    CASE payment_type
        WHEN 0 THEN 'Flex Fare' WHEN 1 THEN 'Kartu kredit' WHEN 2 THEN 'Tunai'
        WHEN 3 THEN 'Tanpa biaya' WHEN 4 THEN 'Sengketa' WHEN 5 THEN 'Tidak diketahui'
        WHEN 6 THEN 'Dibatalkan' ELSE 'Lainnya' END
"""


def bersihkan(raw_dir: Path = RAW_DIR, path_out: Path = PATH_BERSIH) -> dict:
    """Membaca Parquet mentah, membuang baris tidak wajar, lalu menulis Parquet bersih."""
    pola = (Path(raw_dir) / "yellow_tripdata_*.parquet").as_posix()
    zona = (Path(raw_dir) / "taxi_zone_lookup.csv").as_posix()
    con = duckdb.connect()

    # 1) View data mentah: ganti nama kolom + hitung durasi (belum ada yang dibuang)
    con.execute(f"""
        CREATE VIEW mentah AS
        SELECT
            tpep_pickup_datetime  AS waktu_jemput,
            tpep_dropoff_datetime AS waktu_antar,
            date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) AS durasi_detik,
            PULocationID AS id_zona_jemput,
            DOLocationID AS id_zona_antar,
            payment_type,
            passenger_count AS penumpang,
            trip_distance   AS jarak_mil,
            fare_amount     AS tarif,
            tip_amount      AS tip,
            total_amount    AS total,
            cbd_congestion_fee AS biaya_cbd
        FROM read_parquet('{pola}', union_by_name = true)
    """)

    # 2) Laporan: berapa baris yang gagal di tiap aturan (satu baris bisa gagal di >1 aturan)
    n_mentah = con.execute("SELECT count(*) FROM mentah").fetchone()[0]
    laporan = {"baris_mentah": n_mentah, "baris_gagal_per_aturan": {}}
    for nama, syarat in ATURAN.items():
        n_gagal = con.execute(f"SELECT count(*) FROM mentah WHERE NOT ({syarat}) OR ({syarat}) IS NULL").fetchone()[0]
        laporan["baris_gagal_per_aturan"][nama] = {"jumlah": n_gagal, "persen": round(100 * n_gagal / n_mentah, 2)}

    # 3) Tulis data bersih (urut waktu agar filter tanggal bisa melompati row group)
    semua_syarat = " AND ".join(f"({s})" for s in ATURAN.values())
    Path(path_out).parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"""
        COPY (
            SELECT
                m.waktu_jemput,
                CAST(m.waktu_jemput AS DATE)  AS tanggal,
                m.id_zona_jemput,             -- dipakai peta choropleth (cocok dengan shapefile)
                zj.Zone                       AS zona_jemput,
                zj.Borough                    AS borough,
                za.Zone                       AS zona_antar,
                {METODE_BAYAR}                AS metode_bayar,
                m.penumpang,
                m.jarak_mil,
                round(m.durasi_detik / 60.0, 1) AS durasi_menit,
                m.tarif,
                m.tip,
                m.total,
                coalesce(m.biaya_cbd, 0)      AS biaya_cbd
            FROM mentah m
            LEFT JOIN read_csv('{zona}') zj ON m.id_zona_jemput = zj.LocationID
            LEFT JOIN read_csv('{zona}') za ON m.id_zona_antar  = za.LocationID
            WHERE {semua_syarat}
            ORDER BY m.waktu_jemput
        ) TO '{Path(path_out).as_posix()}' (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE 122880)
    """)

    n_bersih = con.execute(f"SELECT count(*) FROM read_parquet('{Path(path_out).as_posix()}')").fetchone()[0]
    laporan["baris_bersih"] = n_bersih
    laporan["baris_dibuang"] = n_mentah - n_bersih
    laporan["persen_dibuang"] = round(100 * (n_mentah - n_bersih) / n_mentah, 2)
    laporan["ukuran_file_bersih_mb"] = round(Path(path_out).stat().st_size / 1e6, 1)
    con.close()

    PATH_LAPORAN.parent.mkdir(parents=True, exist_ok=True)
    PATH_LAPORAN.write_text(json.dumps(laporan, indent=2))
    return laporan


if __name__ == "__main__":
    print(json.dumps(bersihkan(), indent=2))