"""Load the daily SKU demand export into one matrix.

The file is the anonymised export already published in the retail-sales-forecasting
repo: 60 SKUs, 73 days, one row per SKU per day. Fridays are near zero because the
shop is shut, which is the kind of calendar effect a split can hide.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "daily_units.csv"


@dataclass
class Panel:
    skus: list[str]
    dates: list[str]
    values: list[list[float]]  # rows: sku, columns: day

    @property
    def n_days(self) -> int:
        return len(self.dates)

    def value(self, sku_index: int, day: int) -> float:
        return self.values[sku_index][day]


def load(path: Path | None = None) -> Panel:
    rows: dict[str, dict[str, float]] = {}
    dates: set[str] = set()
    with (path or DATA).open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.setdefault(row["sku"], {})[row["date"]] = float(row["units"])
            dates.add(row["date"])
    ordered_dates = sorted(dates)
    skus = sorted(rows)
    values = [[rows[sku].get(day, 0.0) for day in ordered_dates] for sku in skus]
    return Panel(skus=skus, dates=ordered_dates, values=values)


def weekday(date: str) -> int:
    """Monday = 0. Date strings are ISO, so this needs no calendar library."""
    import datetime

    return datetime.date.fromisoformat(date).weekday()
