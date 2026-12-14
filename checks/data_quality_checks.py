import duckdb
import pytest

from src.cleaning.clean import ringkasan_kualitas


def make_connection():
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE mentah (
            timestamp TIMESTAMP, PULocationID INTEGER, DOLocationID INTEGER,
            payment_type INTEGER, trip_distance DOUBLE, nilai_metrik DOUBLE,
            passenger_count INTEGER, total_amount DOUBLE, tip_amount DOUBLE
        )
    """)
    con.execute("""
        INSERT INTO mentah VALUES
        ('2025-01-01 08:00:00', 1, 2, 1, 2.5, 10, 1, 12, 2),
        ('2025-01-01 08:00:00', 1, 2, 1, 2.5, 10, 1, 12, 2),
        ('2025-01-02 08:00:00', NULL, 2, 1, 2.5, 10, 1, 12, 2),
        ('2025-01-03 08:00:00', 1, 2, 1, 2.5, NULL, 1, 12, 2)
    """)
    return con


def test_null_kolom_wajib_terhitung():
    con = make_connection()
    try:
        hasil = ringkasan_kualitas(con)
        assert hasil["null_per_kolom_wajib"]["PULocationID"] == 1
        assert hasil["null_per_kolom_wajib"]["nilai_metrik"] == 1
        assert hasil["baris_dengan_null_wajib"] == 2
    finally:
        con.close()


def test_duplikat_identitas_perjalanan_terhitung():
    con = make_connection()
    try:
        hasil = ringkasan_kualitas(con)
        assert hasil["duplikat_identitas_perjalanan"] == 1
    finally:
        con.close()


def test_nama_view_tidak_valid_ditolak():
    con = make_connection()
    try:
        with pytest.raises(ValueError):
            ringkasan_kualitas(con, 'mentah; DROP TABLE mentah')
    finally:
        con.close()
