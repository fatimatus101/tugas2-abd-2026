
"""Pengujian seluruh fungsi backend DuckDB dan Polars."""

from src.queries import (
    buat_koneksi,
    opsi_filter,
    bangun_filter,
    query_kpi,
    query_agregasi_temporal,
    query_ringkasan_wilayah,
    query_distribusi_kategori,
    query_top_n,
    query_pola_jam,
    query_cbd_harian,
    query_hari_tersibuk,
    query_bulanan,
    perubahan_akhir_vs_awal,
    query_running_total,
    query_per_id_zona,
    query_sampel_acak,
    query_sampel,
    profil_data,
    hitung_moving_average_polars,
    deteksi_anomali_iqr_polars,
    pivot_heatmap,
    ukur,
)


def tampilkan_hasil(nama, df):
    print(f"\n{'=' * 55}")
    print(nama)
    print(f"Jumlah baris hasil: {df.height}")
    print(df.head(5))


def main():
    print("MEMULAI PENGUJIAN BACKEND")
    print("=" * 55)

    # 1. Koneksi DuckDB
    con = buat_koneksi()
    print("[OK] Koneksi DuckDB berhasil.")

    try:
        # 2. Opsi filter
        opsi = opsi_filter(con)

        print("\n[1] OPSI FILTER")
        print("Borough:", opsi["borough"])
        print("Wilayah:", opsi["wilayah"][:5])
        print("Kategori:", opsi["kategori"])
        print("Tanggal:", opsi["tgl_min"], "-", opsi["tgl_max"])

        # 3. Filter satu borough untuk pengujian
        borough = opsi["borough"][0]
        where, params = bangun_filter(
            borough=(borough,)
        )

        print("\n[2] FILTER SQL")
        print(where)
        print(params)

        # 4. KPI
        kpi, waktu_kpi = ukur(
            query_kpi, con, where, params
        )

        print("\n[3] KPI")
        for key, value in kpi.items():
            print(f"{key}: {value}")

        print(f"Waktu eksekusi: {waktu_kpi:.4f} detik")

        # 5. Agregasi temporal
        temporal = query_agregasi_temporal(
            con, where, params,
            interval="day",
            metric_col="nilai_metrik"
        )
        tampilkan_hasil("4. AGREGASI TEMPORAL", temporal)

        # 6. Ringkasan wilayah
        wilayah = query_ringkasan_wilayah(
            con, where, params,
            level="wilayah"
        )
        tampilkan_hasil("5. RINGKASAN WILAYAH", wilayah)

        # 7. Distribusi kategori
        kategori = query_distribusi_kategori(
            con, where, params
        )
        tampilkan_hasil("6. DISTRIBUSI KATEGORI", kategori)

        # 8. Top 10 zona
        top_zona = query_top_n(
            con, where, params,
            group_col="wilayah",
            metric_col="nilai_metrik",
            n=10
        )
        tampilkan_hasil("7. TOP 10 ZONA", top_zona)

        # 9. Pola hari dan jam
        pola = query_pola_jam(
            con, where, params
        )
        tampilkan_hasil("8. POLA JAM", pola)

        # 10. Congestion pricing
        cbd = query_cbd_harian(
            con, where, params
        )
        tampilkan_hasil("9. CBD HARIAN", cbd)

        # 11. Hari tersibuk
        tersibuk = query_hari_tersibuk(
            con, where, params
        )
        print("\n[10] HARI TERSIBUK")
        print(tersibuk)

        # 12. Perbandingan bulanan
        bulanan = query_bulanan(
            con, where, params
        )
        tampilkan_hasil("11. ANALISIS BULANAN", bulanan)

        perubahan = perubahan_akhir_vs_awal(bulanan)
        print("Perubahan awal ke akhir:", perubahan)

        # 13. Running total
        running = query_running_total(
            con, where, params
        )
        tampilkan_hasil("12. TOTAL KUMULATIF", running)

        # 14. Agregasi per ID zona
        per_zona = query_per_id_zona(
            con, where, params
        )
        tampilkan_hasil("13. AGREGASI ID ZONA", per_zona)

        # 15. Sampel acak
        sampel = query_sampel_acak(
            con, where, params, n=2000
        )
        tampilkan_hasil("14. SAMPEL ACAK", sampel)

        # 16. Sampel data detail
        detail = query_sampel(
            con, where, params, limit=100
        )
        tampilkan_hasil("15. DATA DETAIL", detail)

        # 17. Profil data
        profil = profil_data(con)
        tampilkan_hasil("16. PROFIL DATA", profil)

        # 18. Moving average Polars
        ma = hitung_moving_average_polars(
            temporal,
            col_name="volume",
            window_size=7
        )
        tampilkan_hasil("17. MOVING AVERAGE 7 HARI", ma)

        # 19. Deteksi anomali
        anomali = deteksi_anomali_iqr_polars(
            ma.drop_nulls(subset=["volume"]),
            col_name="volume"
        )
        tampilkan_hasil("18. DETEKSI ANOMALI", anomali)

        # 20. Pivot heatmap
        heatmap = pivot_heatmap(pola)
        tampilkan_hasil("19. PIVOT HEATMAP", heatmap)

        print("\n" + "=" * 55)
        print("SELURUH PENGUJIAN BACKEND SELESAI")
        print("=" * 55)

    finally:
        con.close()


if __name__ == "__main__":
    main()
