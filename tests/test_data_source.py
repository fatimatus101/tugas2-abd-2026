
from pathlib import Path
import pytest

from src import queries as q


def test_local_data_source(tmp_path, monkeypatch):
    dataset = tmp_path / "sample.parquet"
    dataset.touch()

    monkeypatch.setenv("DATA_SOURCE", "local")

    result = q.get_data_source(dataset)

    assert Path(result).exists()


def test_huggingface_path_missing(monkeypatch):
    monkeypatch.setenv("DATA_SOURCE", "huggingface")
    monkeypatch.delenv("HF_PARQUET_PATH", raising=False)

    with pytest.raises(ValueError):
        q.get_data_source()


def test_invalid_data_source(monkeypatch):
    monkeypatch.setenv("DATA_SOURCE", "invalid")

    with pytest.raises(ValueError):
        q.get_data_source()


def test_filter_parameterized():
    where, params = q.bangun_filter(
        borough=["Manhattan", "Queens"]
    )

    assert "?" in where
    assert params == ["Manhattan", "Queens"]


def test_filter_invalid_date():
    from datetime import date

    with pytest.raises(ValueError):
        q.bangun_filter(
            tgl_awal=date(2025, 3, 31),
            tgl_akhir=date(2025, 1, 1)
        )
