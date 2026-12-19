from src import data, features


def test_panel_shape():
    panel = data.load()
    assert len(panel.skus) == 60
    assert panel.n_days == 73
    assert all(len(row) == panel.n_days for row in panel.values)


def test_honest_features_never_read_the_target_day():
    """Change the target day's value and nothing in the honest features may move."""
    panel = data.load()
    before = features.honest_row(panel, 0, 40)
    panel.values[0][40] = panel.values[0][40] + 500
    after = features.honest_row(panel, 0, 40)
    assert before.features == after.features
    assert after.target != before.target


def test_leaky_features_do_move_with_the_target_day():
    panel = data.load()
    before = features.leaky_row(panel, 0, 40)
    panel.values[0][41] = panel.values[0][41] + 500
    after = features.leaky_row(panel, 0, 40)
    assert before.features != after.features


def test_warmup_rows_are_skipped():
    panel = data.load()
    rows = features.build(panel)
    assert min(row.day for row in rows) == 29
    assert len(rows) == 60 * (73 - 29)


def test_friday_flag_matches_the_calendar():
    panel = data.load()
    rows = [features.honest_row(panel, 0, day) for day in range(29, panel.n_days)]
    flagged = [panel.dates[row.day] for row in rows if row.features[-1] == 1.0]
    assert flagged and all(data.weekday(day) == 4 for day in flagged)
