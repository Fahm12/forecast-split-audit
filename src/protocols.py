"""Three ways to split the same rows, from careless to honest."""
from __future__ import annotations

import random

from src.features import Row

HORIZON = 14


def random_split(rows: list[Row], share: float = 0.2, seed: int = 7) -> tuple[list[Row], list[Row]]:
    """Shuffle every (sku, day) row. Tomorrow sits in training next to today."""
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    cut = int(len(shuffled) * (1 - share))
    return shuffled[:cut], shuffled[cut:]


def last_block(rows: list[Row], panel, horizon: int = HORIZON) -> tuple[list[Row], list[Row]]:
    """The final ``horizon`` days of every SKU, which is what a forecast is for."""
    last = panel.n_days - 1
    train = [r for r in rows if r.day <= last - horizon]
    test = [r for r in rows if r.day > last - horizon]
    return train, test


def rolling_origin(rows: list[Row], panel, folds: int = 2, horizon: int = HORIZON):
    """Expanding window: train on everything before the origin, test the next block."""
    last = panel.n_days - 1
    out = []
    for fold in range(folds):
        test_end = last - fold * horizon
        test_start = test_end - horizon + 1
        train = [r for r in rows if r.day < test_start]
        test = [r for r in rows if test_start <= r.day <= test_end]
        out.append((train, test))
    return list(reversed(out))
