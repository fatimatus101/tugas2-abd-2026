"""Test untuk src/queries.py (peran Data Backend).

Jalankan dari akar repo:
    python -m pytest -q

Memakai tabel kecil buatan sendiri (240 baris, 10 hari, Jan 2025),
sehingga tidak perlu mengunduh dataset asli.
"""

import duckdb
import polars as pl
import pytest

from src import queries as q


@pytest.fixture
def con():
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE transaksi AS
        SELECT *, CAST("timestamp" AS DATE) AS tanggal FROM (
            SELECT
                'Zona ' || (range % 3)                              AS wilayah,
                CASE WHEN range % 2 = 0 THEN 'Manhattan'
                     ELSE 'Queens' END                              AS borough,
                CASE WHEN range % 4 = 0 THEN 'Kartu'
                     ELSE 'Tunai' END                               AS kategori,
                range % 3 + 1                                       AS PULocationID,
                TIMESTAMP '2025-01-01 00:00:00' + INTERVAL (range) HOUR AS "timestamp",
                10.0 + range % 20                                   AS nilai_metrik,
                5 + range % 30                                      AS durasi_menit,
                1.0 + range % 10                                    AS trip_distance,
                20.0 + range % 15                                   AS total_amount,
                range % 5 * 1.0                                     AS tip_amount,
                CASE WHEN range % 2 = 0 THEN 0.75 ELSE 0.0 END      AS cbd_congestion_fee
            FROM range(240)
        )
    """)
    yield con
    con.close()


def test_filter_kosong():
    assert q.bangun_filter() == ("", [])


def test_filter_borough_berparameter():
    where, params = q.bangun_filter(borough=("Manhattan", "Queens"))
    assert where == "WHERE borough IN (?, ?)"
    assert params == ["Manhattan", "Queens"]


def test_kpi_total_dan_persen_cbd(con):
    where, params = q.bangun_filter()
    kpi = q.query_kpi(con, where, params)
    assert kpi["total_transaksi"] == 240
    assert kpi["persen_kena_cbd"] == pytest.approx(50.0)


def test_filter_borough_mengurangi_baris(con):
    where, params = q.bangun_filter(borough=("Manhattan",))
    kpi = q.query_kpi(con, where, params)
    assert kpi["total_transaksi"] == 120


def test_ringkasan_wilayah_satu_baris_per_wilayah(con):
    where, params = q.bangun_filter()
    hasil = q.query_ringkasan_wilayah(con, where, params, level="wilayah")
    assert hasil.height == 3
    assert hasil["total_transaksi"].sum() == 240


def test_agregasi_temporal_harian_terurut(con):
    where, params = q.bangun_filter()
    hasil = q.query_agregasi_temporal(con, where, params, interval="day")
    assert hasil.height == 10
    assert hasil["volume"].sum() == 240
    assert hasil["periode_waktu"].is_sorted()


def test_agregasi_temporal_menolak_interval_tidak_valid(con):
    where, params = q.bangun_filter()
    with pytest.raises(ValueError):
        q.query_agregasi_temporal(con, where, params, interval="1 DAY")


def test_distribusi_kategori_total_100_persen(con):
    where, params = q.bangun_filter()
    hasil = q.query_distribusi_kategori(con, where, params)
    assert hasil["persentase_kontribusi"].sum() == pytest.approx(100.0)


def test_top_n_membatasi_jumlah_baris(con):
    where, params = q.bangun_filter()
    hasil = q.query_top_n(con, where, params, group_col="wilayah", n=2)
    assert hasil.height == 2


def test_running_total_berakhir_di_total(con):
    where, params = q.bangun_filter()
    hasil = q.query_running_total(con, where, params)
    assert hasil["total_berjalan"][-1] == 240


def test_perubahan_akhir_vs_awal():
    df = pl.DataFrame({"volume": [100, 150]})
    assert q.perubahan_akhir_vs_awal(df) == pytest.approx(50.0)
    assert q.perubahan_akhir_vs_awal(df.head(1)) is None


def test_moving_average_7_hari():
    df = pl.DataFrame({"volume": [1, 2, 3, 4, 5, 6, 7, 8]})
    hasil = q.hitung_moving_average_polars(df, "volume", 7)
    assert hasil["ma_7d"][5] is None
    assert hasil["ma_7d"][6] == pytest.approx(4.0)


def test_deteksi_anomali_iqr():
    df = pl.DataFrame({"volume": [10] * 9 + [1000]})
    hasil = q.deteksi_anomali_iqr_polars(df, "volume")
    assert hasil["is_outlier"].to_list() == [False] * 9 + [True]