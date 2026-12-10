
"""Validasi dataset hasil cleaning NYC TLC Yellow Taxi."""

from pathlib import Path
import duckdb
import json

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = ROOT / "data" / "processed" / "trips_2025q1.parquet"
REPORT_PATH = ROOT / "reports" / "cleaning_report.json"


def main():
    print("=" * 60)
    print("VALIDASI DATASET NYC TLC YELLOW TAXI")
    print("=" * 60)

    # 1. Pastikan file tersedia
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {DATA_PATH}"
        )

    print(f"\nFile: {DATA_PATH.name}")
    print(f"Ukuran: {DATA_PATH.stat().st_size / 1e6:.2f} MB")

    con = duckdb.connect()

    # 2. Membaca struktur kolom
    schema = con.execute(
        f"DESCRIBE SELECT * FROM read_parquet('{DATA_PATH.as_posix()}')"
    ).fetchdf()

    print("\n[1] STRUKTUR KOLOM")
    print(schema.to_string(index=False))

    # 3. Jumlah baris
    total = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{DATA_PATH.as_posix()}')"
    ).fetchone()[0]

    print("\n[2] JUMLAH DATA")
    print(f"Total baris: {total:,}")

    # 4. Rentang waktu
    waktu = con.execute(f"""
        SELECT
            MIN("timestamp") AS waktu_awal,
            MAX("timestamp") AS waktu_akhir,
            COUNT(DISTINCT tanggal) AS jumlah_hari
        FROM read_parquet('{DATA_PATH.as_posix()}')
    """).fetchone()

    print("\n[3] RENTANG WAKTU")
    print(f"Awal       : {waktu[0]}")
    print(f"Akhir      : {waktu[1]}")
    print(f"Jumlah hari: {waktu[2]}")

    # 5. Missing values
    nulls = con.execute(f"""
        SELECT
            COUNT(*) FILTER (
                WHERE wilayah IS NULL
            ) AS null_wilayah,

            COUNT(*) FILTER (
                WHERE borough IS NULL
            ) AS null_borough,

            COUNT(*) FILTER (
                WHERE nilai_metrik IS NULL
            ) AS null_tarif,

            COUNT(*) FILTER (
                WHERE durasi_menit IS NULL
            ) AS null_durasi,

            COUNT(*) FILTER (
                WHERE trip_distance IS NULL
            ) AS null_jarak

        FROM read_parquet('{DATA_PATH.as_posix()}')
    """).fetchone()

    print("\n[4] MISSING VALUES")
    print(f"Wilayah : {nulls[0]:,}")
    print(f"Borough : {nulls[1]:,}")
    print(f"Tarif   : {nulls[2]:,}")
    print(f"Durasi  : {nulls[3]:,}")
    print(f"Jarak   : {nulls[4]:,}")

    # 6. Validasi aturan cleaning
    invalid = con.execute(f"""
        SELECT COUNT(*)
        FROM read_parquet('{DATA_PATH.as_posix()}')
        WHERE
            durasi_menit NOT BETWEEN 1 AND 180
            OR trip_distance <= 0
            OR trip_distance >= 100
            OR nilai_metrik <= 0
            OR nilai_metrik >= 500
    """).fetchone()[0]

    print("\n[5] VALIDASI ATURAN CLEANING")
    print(f"Baris tidak valid: {invalid:,}")

    # 7. Profil kategori pembayaran
    kategori = con.execute(f"""
        SELECT
            kategori,
            COUNT(*) AS jumlah
        FROM read_parquet('{DATA_PATH.as_posix()}')
        GROUP BY kategori
        ORDER BY jumlah DESC
    """).fetchdf()

    print("\n[6] DISTRIBUSI PEMBAYARAN")
    print(kategori.to_string(index=False))

    # 8. Baca laporan cleaning
    if REPORT_PATH.exists():
        laporan = json.loads(
            REPORT_PATH.read_text(encoding="utf-8")
        )
        print("\n[7] LAPORAN CLEANING")
        print(json.dumps(laporan, indent=2))

    # 9. Kesimpulan
    print("\n[8] STATUS VALIDASI")

    assert total > 1_000_000, "Jumlah data tidak memenuhi syarat"
    assert invalid == 0, "Masih terdapat data tidak valid"

    print("Dataset lolos validasi aturan cleaning.")

    con.close()


if __name__ == "__main__":
    main()
