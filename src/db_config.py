
"""Konfigurasi bersama untuk koneksi DuckDB."""

from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def konfigurasi_duckdb(con) -> None:
    """Atur batas memori dan direktori temporary DuckDB."""

    memory_limit = os.getenv(
        "DUCKDB_MEMORY_LIMIT", "2GB"
    ).strip().upper()

    if not re.fullmatch(
        r"\d+(?:\.\d+)?\s*(?:B|KB|MB|GB|TB)",
        memory_limit
    ):
        raise ValueError(
            "DUCKDB_MEMORY_LIMIT tidak valid. "
            "Contoh: 512MB, 1GB, 2GB."
        )

    temp_setting = os.getenv(
        "DUCKDB_TEMP_DIRECTORY", "data/temp"
    ).strip()

    if not temp_setting:
        raise ValueError(
            "DUCKDB_TEMP_DIRECTORY tidak boleh kosong."
        )

    temp_path = Path(temp_setting)

    if not temp_path.is_absolute():
        temp_path = ROOT / temp_path

    temp_path.mkdir(parents=True, exist_ok=True)

    temp_path_sql = (
        temp_path.resolve()
        .as_posix()
        .replace("'", "''")
    )

    con.execute(
        f"SET memory_limit = '{memory_limit}'"
    )

    con.execute(
        f"SET temp_directory = '{temp_path_sql}'"
    )
