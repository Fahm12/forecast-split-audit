"""Feature builders: one honest, one that leaks.

Honest features for day ``t`` are computed from days before ``t`` only. The leaky
builder is the mistake people actually make: a rolling window written with
``values[t-3:t+4]`` so the window is centred on the target day. Nothing about the
code looks wrong, the number it produces looks great, and only a split that keeps
time in order can tell you it is not a forecast.
"""
from __future__ import annotations

from dataclasses import dataclass

from src.data import Panel, weekday

HONEST = ["mean7", "mean14", "mean28", "std7", "frac_active28", "days_since_sale",
          "trend_7v14", "dow", "is_friday"]
LEAKY = HONEST + ["mean_centred7", "mean_centred3"]


@dataclass
class Row:
    sku: int
    day: int
    features: list[float]
    target: float


def _mean(values: list[float], start: int, end: int) -> float:
    window = values[max(start, 0):max(end, 0)]
    return sum(window) / len(window) if window else 0.0


def _std(values: list[float], start: int, end: int) -> float:
    window = values[max(start, 0):max(end, 0)]
    if len(window) < 2:
        return 0.0
    mean = sum(window) / len(window)
    return (sum((v - mean) ** 2 for v in window) / len(window)) ** 0.5


def honest_row(panel: Panel, sku: int, day: int) -> Row | None:
    """Features for day ``day`` from history that ends the day before it."""
    if day < 29:
        return None
    series = panel.values[sku]
    history = series[:day]
    mean7 = _mean(series, day - 7, day)
    mean14 = _mean(series, day - 14, day)
    mean28 = _mean(series, day - 28, day)
    active = sum(1 for v in series[day - 28:day] if v > 0)
    since_sale = 0
    for back in range(day - 1, max(day - 60, -1), -1):
        if series[back] > 0:
            since_sale = day - 1 - back
            break
    else:
        since_sale = 60
    dow = weekday(panel.dates[day])
    features = [mean7, mean14, mean28, _std(series, day - 7, day), active / 28.0,
                float(since_sale), mean7 - mean14, float(dow), 1.0 if dow == 4 else 0.0]
    return Row(sku=sku, day=day, features=features, target=series[day])


def leaky_row(panel: Panel, sku: int, day: int) -> Row | None:
    """The same row plus windows that include the day being predicted."""
    base = honest_row(panel, sku, day)
    if base is None:
        return None
    series = panel.values[sku]
    centred7 = _mean(series, day - 3, day + 4)
    centred3 = _mean(series, day - 1, day + 2)
    return Row(sku=sku, day=day, features=base.features + [centred7, centred3],
               target=base.target)


def target_row(panel: Panel, sku: int, day: int) -> Row | None:
    """The leak nobody argues about: the target day's own value as a feature."""
    base = honest_row(panel, sku, day)
    if base is None:
        return None
    return Row(sku=sku, day=day, features=base.features + [panel.values[sku][day]],
               target=base.target)


def build(panel: Panel, mode: str = "honest") -> list[Row]:
    builder = {"honest": honest_row, "leaky": leaky_row, "target": target_row}[mode]
    rows = []
    for sku in range(len(panel.skus)):
        for day in range(panel.n_days):
            row = builder(panel, sku, day)
            if row is not None:
                rows.append(row)
    return rows
