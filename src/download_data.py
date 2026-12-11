"""Pengunduh dataset NYC TLC Yellow Taxi Jan-Mar 2025 dan taxi-zone shapefile."""
from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

import duckdb
import requests
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DEFAULT_MONTHS = ("2025-01", "2025-02", "2025-03")
BASE_URL = "https://d37ci6vzurychx.cloudfront.net"
MAX_TOTAL_BYTES = 600 * 1024 * 1024

FILES = [
    *(f"trip-data/yellow_tripdata_{month}.parquet" for month in DEFAULT_MONTHS),
    "misc/taxi_zone_lookup.csv",
]
SHAPEFILE = "misc/taxi_zones.zip"
SHAPEFILE_ZIP = RAW_DIR / "taxi_zones.zip"
SHAPEFILE_DIR = RAW_DIR / "taxi_zones_extracted"


def remote_size(url: str) -> int:
    response = requests.head(url, allow_redirects=True, timeout=30)
    response.raise_for_status()
    return int(response.headers.get("Content-Length", 0))


def download(url: str, destination: Path, expected_size: int = 0) -> Path:
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists() and (
        not expected_size or destination.stat().st_size == expected_size
    ):
        print(
            f"[LEWATI] {destination.name} sudah tersedia "
            f"({destination.stat().st_size / 1_000_000:.1f} MB)"
        )
        return destination

    destination.unlink(missing_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")

    try:
        with requests.get(url, stream=True, timeout=(30, 180)) as response:
            response.raise_for_status()
            total = int(response.headers.get("Content-Length", expected_size or 0))
            with temporary.open("wb") as output, tqdm(
                total=total or None,
                unit="B",
                unit_scale=True,
                desc=destination.name,
            ) as progress:
                for chunk in response.iter_content(1024 * 1024):
                    if chunk:
                        output.write(chunk)
                        progress.update(len(chunk))

        actual_size = temporary.stat().st_size
        if expected_size and actual_size != expected_size:
            raise RuntimeError(
                f"Ukuran unduhan {destination.name} tidak sesuai "
                f"(expected={expected_size}, actual={actual_size})."
            )

        temporary.replace(destination)
        return destination
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def download_shapefile() -> Path:
    """Unduh ZIP shapefile jika belum ada atau file lokal tidak valid."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if SHAPEFILE_ZIP.exists():
        try:
            with zipfile.ZipFile(SHAPEFILE_ZIP) as archive:
                if archive.testzip() is None:
                    return SHAPEFILE_ZIP
        except (zipfile.BadZipFile, OSError):
            SHAPEFILE_ZIP.unlink(missing_ok=True)

    url = f"{BASE_URL}/{SHAPEFILE}"
    try:
        expected_size = remote_size(url)
    except requests.RequestException:
        expected_size = 0

    print("\\nMengunduh taxi-zone shapefile")
    downloaded = download(url, SHAPEFILE_ZIP, expected_size)
    with zipfile.ZipFile(downloaded) as archive:
        bad_member = archive.testzip()
        if bad_member:
            downloaded.unlink(missing_ok=True)
            raise RuntimeError(f"ZIP shapefile rusak pada file: {bad_member}")
    return downloaded


def ensure_shapefile() -> Path:
    """Pastikan ZIP dan berkas .shp tersedia; unduh dan ekstrak otomatis."""
    expected_shp = SHAPEFILE_DIR / "taxi_zones" / "taxi_zones.shp"
    if expected_shp.exists():
        return expected_shp

    archive_path = download_shapefile()
    SHAPEFILE_DIR.mkdir(parents=True, exist_ok=True)

    root = SHAPEFILE_DIR.resolve()
    with zipfile.ZipFile(archive_path) as archive:
        # Prevent path traversal entries inside an untrusted ZIP archive.
        for member in archive.infolist():
            target = (SHAPEFILE_DIR / member.filename).resolve()
            if target != root and root not in target.parents:
                raise RuntimeError(
                    f"Path tidak aman di dalam ZIP shapefile: {member.filename}"
                )
        archive.extractall(SHAPEFILE_DIR)

    candidates = list(SHAPEFILE_DIR.rglob("taxi_zones.shp"))
    if not candidates:
        raise FileNotFoundError(
            "ZIP berhasil diunduh tetapi taxi_zones.shp tidak ditemukan setelah ekstraksi."
        )
    return candidates[0]


def download_all(with_shapefile: bool = False) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    files = FILES + ([SHAPEFILE] if with_shapefile else [])

    sizes: dict[str, int] = {}
    for relative_path in files:
        try:
            sizes[relative_path] = remote_size(f"{BASE_URL}/{relative_path}")
        except requests.RequestException:
            sizes[relative_path] = 0

    known_total = sum(sizes.values())
    if known_total and known_total > MAX_TOTAL_BYTES:
        raise RuntimeError(
            f"Total ukuran {known_total / 1_000_000:.1f} MB melebihi "
            "batas 600 MB. Unduhan dibatalkan."
        )

    for relative_path in files:
        print(f"\\nMengunduh {relative_path}")
        destination = RAW_DIR / Path(relative_path).name
        download(
            f"{BASE_URL}/{relative_path}",
            destination,
            sizes[relative_path],
        )


def verify() -> dict:
    files = sorted(RAW_DIR.glob("yellow_tripdata_*.parquet"))
    if not files:
        raise FileNotFoundError(
            f"File Parquet mentah tidak ditemukan di {RAW_DIR}. "
            "Jalankan python -m src.download_data."
        )

    connection = duckdb.connect()
    try:
        pattern = (RAW_DIR / "yellow_tripdata_*.parquet").as_posix()
        rows = connection.execute(
            f"SELECT count(*) FROM read_parquet('{pattern}', union_by_name=true)"
        ).fetchone()[0]
    finally:
        connection.close()

    included = files + (
        [RAW_DIR / "taxi_zone_lookup.csv"]
        if (RAW_DIR / "taxi_zone_lookup.csv").exists()
        else []
    )
    size = sum(path.stat().st_size for path in included)
    result = {
        "file_parquet": [path.name for path in files],
        "jumlah_baris": rows,
        "ukuran_file_mb": round(size / 1_000_000, 2),
        "syarat_lebih_dari_1_juta_baris": rows > 1_000_000,
        "lookup_zona_tersedia": (RAW_DIR / "taxi_zone_lookup.csv").exists(),
        "shapefile_zip_tersedia": SHAPEFILE_ZIP.exists(),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--with-shapefile", action="store_true")
    parser.add_argument(
        "--shapefile-only",
        action="store_true",
        help="Unduh dan ekstrak taxi-zone shapefile saja.",
    )
    args = parser.parse_args()

    if args.verify:
        verify()
    elif args.shapefile_only:
        print(f"Shapefile tersedia: {ensure_shapefile()}")
    else:
        download_all(args.with_shapefile)
        print("\\nPengunduhan selesai.")


if __name__ == "__main__":
    main()
