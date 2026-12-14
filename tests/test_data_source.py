"""Pengujian konfigurasi dan koneksi sumber data backend.

Penting untuk CI:
- Tidak membuat koneksi DuckDB saat modul di-import.
- Tidak mengunduh dataset TLC atau mengakses Hugging Face sungguhan.
- Semua file Parquet pengujian dibuat di direktori sementara pytest.
"""

from __future__ import annotations

import sys
import types
from datetime import date, datetime
from pathlib import Path

import polars as pl
import pytest

from src import queries as q


def buat_parquet_uji(path: Path) -> Path:
    """Buat Parquet kecil agar pengujian tidak bergantung pada dataset asli."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    pl.DataFrame(
        {
            "timestamp": [datetime(2025, 1, 1, 8, 0)],
            "tanggal": [date(2025, 1, 1)],
            "borough": ["Manhattan"],
            "wilayah": ["Midtown"],
            "kategori": ["Kartu kredit"],
            "nilai_metrik": [15.0],
            "durasi_menit": [12.0],
            "trip_distance": [2.5],
            "tip_amount": [2.0],
            "total_amount": [17.0],
            "cbd_congestion_fee": [0.0],
        }
    ).write_parquet(path)

    return path


def test_data_source_default_lokal(monkeypatch):
    """Sumber data default adalah lokal jika env belum diatur."""
    monkeypatch.delenv("DATA_SOURCE", raising=False)

    assert q.get_data_source() == "local"


@pytest.mark.parametrize("source", ["LOCAL", "local", " huggingface "])
def test_data_source_membaca_environment(monkeypatch, source):
    """Nilai sumber data dinormalisasi menjadi huruf kecil dan tanpa spasi."""
    monkeypatch.setenv("DATA_SOURCE", source)

    expected = source.strip().lower()
    assert q.get_data_source() == expected


def test_data_source_tidak_valid_ditolak(monkeypatch):
    monkeypatch.setenv("DATA_SOURCE", "database_tidak_dikenal")

    with pytest.raises(ValueError, match="DATA_SOURCE tidak valid"):
        q.get_data_source()


def test_huggingface_path_kosong_ditolak(monkeypatch):
    monkeypatch.setenv("DATA_SOURCE", "huggingface")
    monkeypatch.delenv("HF_PARQUET_PATH", raising=False)

    with pytest.raises(ValueError, match="HF_PARQUET_PATH belum diisi"):
        q._huggingface_file()


def test_format_huggingface_tidak_valid_ditolak(monkeypatch):
    monkeypatch.setenv("HF_PARQUET_PATH", "hf://repo/tanpa-format-datasets")

    with pytest.raises(ValueError, match="Format HF_PARQUET_PATH tidak dikenali"):
        q._huggingface_file()


def test_huggingface_file_memanggil_hub_download(monkeypatch, tmp_path):
    """Resolusi hf:// diuji dengan mock; CI tidak membutuhkan internet/token."""
    file_parquet = tmp_path / "dataset.parquet"
    file_parquet.write_bytes(b"parquet-placeholder")

    panggilan = {}

    def fake_hf_hub_download(**kwargs):
        panggilan.update(kwargs)
        return str(file_parquet)

    fake_module = types.ModuleType("huggingface_hub")
    fake_module.hf_hub_download = fake_hf_hub_download
    monkeypatch.setitem(sys.modules, "huggingface_hub", fake_module)

    monkeypatch.setenv(
        "HF_PARQUET_PATH",
        "hf://datasets/FarrelElian/trips_2025q1/trips_2025q1.parquet",
    )

    hasil = q._huggingface_file()

    assert hasil == file_parquet
    assert panggilan == {
        "repo_id": "FarrelElian/trips_2025q1",
        "filename": "trips_2025q1.parquet",
        "repo_type": "dataset",
    }


def test_siapkan_data_huggingface_tidak_menjalankan_cleaning(monkeypatch):
    """Sumber HF tidak boleh memicu pengunduhan dan cleaning data lokal."""
    monkeypatch.setenv("DATA_SOURCE", "huggingface")

    with pytest.raises(RuntimeError, match="hanya untuk sumber lokal"):
        q.siapkan_data()


def test_buat_koneksi_lokal_membuat_view_transaksi(monkeypatch, tmp_path):
    """Koneksi lokal diuji memakai Parquet kecil sementara."""
    parquet = buat_parquet_uji(tmp_path / "lokal.parquet")
    monkeypatch.setenv("DATA_SOURCE", "local")
    monkeypatch.setattr(q, "siapkan_data", lambda path=None: parquet)

    con = q.buat_koneksi(parquet)
    try:
        jumlah = con.execute("SELECT COUNT(*) FROM transaksi").fetchone()[0]
        assert jumlah == 1
    finally:
        con.close()


def test_buat_koneksi_huggingface_membuat_view_transaksi(monkeypatch, tmp_path):
    """Koneksi HF diuji dengan file lokal tiruan, tanpa mengakses jaringan."""
    parquet = buat_parquet_uji(tmp_path / "hf_mock.parquet")
    monkeypatch.setenv("DATA_SOURCE", "huggingface")
    monkeypatch.setattr(q, "_huggingface_file", lambda: parquet)

    con = q.buat_koneksi()
    try:
        hasil = con.execute(
            "SELECT borough, COUNT(*) AS jumlah FROM transaksi GROUP BY borough"
        ).fetchone()

        assert hasil == ("Manhattan", 1)
    finally:
        con.close()
