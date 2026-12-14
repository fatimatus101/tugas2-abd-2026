from datetime import date
import pytest

from scripts.evaluate_forecast import (
    calculate_metrics, chronological_split, forecast_weekday_mean,
)


def test_split_kronologis_tidak_mengacak_data():
    rows = [(date(2025, 1, day), day * 10) for day in range(1, 11)]
    train, test = chronological_split(rows, 0.8)
    assert len(train) == 8
    assert len(test) == 2
    assert train[-1][0] < test[0][0]


def test_split_menolak_rasio_tidak_valid():
    with pytest.raises(ValueError):
        chronological_split([(date(2025, 1, 1), 10), (date(2025, 1, 2), 12)], 1.0)


def test_forecast_dan_metrik_rmse_mae():
    train = [(date(2025, 1, 6), 100), (date(2025, 1, 13), 120)]
    test = [(date(2025, 1, 20), 110)]
    pred = forecast_weekday_mean(train, test)
    metrics = calculate_metrics([110], pred)
    assert pred == [110.0]
    assert metrics["mae"] == 0.0
    assert metrics["rmse"] == 0.0
