from src import data, features, protocols


def test_random_split_is_shuffled_not_ordered():
    panel = data.load()
    rows = features.build(panel)
    train, test = protocols.random_split(rows)
    assert len(test) == round(len(rows) * 0.2)
    assert set(id(r) for r in train).isdisjoint(id(r) for r in test)
    assert max(r.day for r in test) > min(r.day for r in test)


def test_last_block_holds_out_the_final_days():
    panel = data.load()
    rows = features.build(panel)
    train, test = protocols.last_block(rows, panel)
    assert max(r.day for r in train) == panel.n_days - 1 - protocols.HORIZON
    assert min(r.day for r in test) == panel.n_days - protocols.HORIZON


def test_rolling_origin_folds_move_forward_and_never_overlap():
    panel = data.load()
    rows = features.build(panel)
    folds = protocols.rolling_origin(rows, panel)
    assert len(folds) == 2
    (train1, test1), (train2, test2) = folds
    assert max(r.day for r in test1) < min(r.day for r in test2)
    assert max(r.day for r in train1) < min(r.day for r in test1)
    assert len(train2) > len(train1)


def test_backtest_never_trains_on_the_future_of_a_test_row():
    panel = data.load()
    rows = features.build(panel)
    for train, test in protocols.rolling_origin(rows, panel):
        assert max(r.day for r in train) < min(r.day for r in test)
