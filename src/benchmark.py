
"""Benchmark query analitik DuckDB."""

import json
from pathlib import Path

from src.queries import (
    buat_koneksi,
    opsi_filter,
    bangun_filter,
    query_kpi,
    query_agregasi_temporal,
    query_ringkasan_wilayah,
    query_top_n,
    query_distribusi_kategori,
    query_pola_jam,
    ukur,
)


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "benchmark_report.json"


def main():
    con = buat_koneksi()

    try:
        opsi = opsi_filter(con)

        # Menggunakan seluruh borough yang tersedia
        where, params = bangun_filter(
            borough=tuple(opsi["borough"])
        )

        daftar_pengujian = [
            (
                "KPI",
                query_kpi,
                (con, where, params)
            ),
            (
                "Agregasi temporal",
                query_agregasi_temporal,
                (con, where, params)
            ),
            (
                "Ringkasan wilayah",
                query_ringkasan_wilayah,
                (con, where, params)
            ),
            (
                "Top 10 zona",
                query_top_n,
                (con, where, params)
            ),
            (
                "Distribusi kategori",
                query_distribusi_kategori,
                (con, where, params)
            ),
            (
                "Pola jam",
                query_pola_jam,
                (con, where, params)
            ),
        ]

        hasil = []

        print("\nBENCHMARK DUCKDB")
        print("=" * 60)

        for nama, fungsi, args in daftar_pengujian:
            output, durasi = ukur(fungsi, *args)

            jumlah_baris = (
                output.height
                if hasattr(output, "height")
                else None
            )

            hasil.append({
                "query": nama,
                "waktu_detik": round(durasi, 4),
                "jumlah_baris_hasil": jumlah_baris
            })

            print(
                f"{nama:25} | "
                f"{durasi:.4f} detik | "
                f"{jumlah_baris} baris"
            )

        REPORT.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        REPORT.write_text(
            json.dumps(hasil, indent=2),
            encoding="utf-8"
        )

        print("\nLaporan tersimpan:", REPORT)

    finally:
        con.close()


if __name__ == "__main__":
    main()
