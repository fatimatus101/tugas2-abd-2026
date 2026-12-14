"""Evaluasi baseline forecasting jumlah perjalanan harian NYC Yellow Taxi.

Contoh:
  python scripts/evaluate_forecast.py --parquet data/processed/trips_2025q1.parquet

Pemisahan dilakukan kronologis (80% awal untuk latih, 20% akhir untuk uji).
Prediksi baseline = rata-rata jumlah perjalanan pada hari dalam minggu yang sama
berdasarkan data latih saja. Ini baseline pembanding, bukan model produksi.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import mean


def chronological_split(data, train_ratio: float = 0.8):
    if not 0 < train_ratio < 1:
        raise ValueError("train_ratio harus berada di antara 0 dan 1.")
    ordered = sorted(data, key=lambda row: row[0])
    if len(ordered) < 2:
        raise ValueError("Minimal diperlukan dua tanggal untuk train/test split.")
    cut = int(len(ordered) * train_ratio)
    cut = min(max(cut, 1), len(ordered) - 1)
    return ordered[:cut], ordered[cut:]


def forecast_weekday_mean(train_rows, test_rows):
    """Prediksi count test dengan rerata count weekday yang tersedia di train."""
    buckets = {i: [] for i in range(7)}
    for day, count in train_rows:
        buckets[day.weekday()].append(float(count))
    overall = float(mean([count for _, count in train_rows]))
    predictions = []
    for day, _ in test_rows:
        values = buckets[day.weekday()]
        predictions.append(float(mean(values)) if values else overall)
    return predictions


def calculate_metrics(actual, predicted):
    if not actual or len(actual) != len(predicted):
        raise ValueError("Data aktual dan prediksi harus memiliki panjang sama dan tidak kosong.")
    errors = [float(y) - float(p) for y, p in zip(actual, predicted)]
    mae = mean(abs(error) for error in errors)
    rmse = math.sqrt(mean(error ** 2 for error in errors))
    return {"mae": float(mae), "rmse": float(rmse)}


def evaluate(parquet_path: str | Path, train_ratio: float = 0.8) -> dict:
    path = str(Path(parquet_path).resolve()).replace("'", "''")
    import duckdb

    con = duckdb.connect()
    try:
        rows = con.execute(
            f"SELECT CAST(tanggal AS DATE) AS hari, count(*) AS jumlah "
            f"FROM read_parquet('{path}') GROUP BY 1 ORDER BY 1"
        ).fetchall()
    finally:
        con.close()
    train, test = chronological_split(rows, train_ratio)
    predictions = forecast_weekday_mean(train, test)
    metrics = calculate_metrics([count for _, count in test], predictions)
    return {
        "metode": "baseline_rata_rata_hari_dalam_minggu",
        "jumlah_hari": len(rows),
        "hari_latih": len(train),
        "hari_uji": len(test),
        "tanggal_latih_awal": str(train[0][0]),
        "tanggal_latih_akhir": str(train[-1][0]),
        "tanggal_uji_awal": str(test[0][0]),
        "tanggal_uji_akhir": str(test[-1][0]),
        "metrik": metrics,
        "catatan": "Baseline evaluasi kronologis; nilai metrik bukan klaim performa model produksi.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", default="data/processed/trips_2025q1.parquet")
    parser.add_argument("--train-ratio", type=float, default=0.8)
    parser.add_argument("--output", default="reports/forecast_evaluation.json")
    args = parser.parse_args()
    result = evaluate(args.parquet, args.train_ratio)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
