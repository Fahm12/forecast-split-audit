# How much does a split flatter a demand forecast?

One gradient-boosted model, one dataset, and one question: when the same model
reports a different number depending on how the rows are split, which number is
the forecast?

This is the check I should have written before publishing a demand forecast. It
runs the same model three ways on the same 60 SKUs, then runs it twice more with
features that could not exist at the moment of the forecast, to see whether a
split notices.

**العربية:** شرح بالعربي في نهاية الملف ([اضغط هنا](#بالعربي)).

## What it does

```
daily SKU export ──► history-only features ──► HistGradientBoosting ──► three splits ──► WAPE
                             │
                             └──► two leaked feature sets ──► the same three splits ──► why a split is not enough
```

## Numbers

Dataset: the anonymised export already in
[retail-sales-forecasting](https://github.com/Fahm12/retail-sales-forecasting),
60 SKUs over 73 days, 3,652 rows. 60% of the days carry demand, and Fridays are
near zero because the shop is shut, so the calendar matters. Rows start after a
29-day warm-up, which leaves 2,640 rows to split.

| split | rows | MAE | WAPE | bias |
| --- | --- | --- | --- | --- |
| random 80/20 over every (SKU, day) row | 528 | 3.126 | **0.7692** | +0.051 |
| last 14 days of every SKU held out | 840 | 3.496 | 0.7986 | +0.062 |
| rolling-origin backtest, 2 folds of 14 days | 1,680 | 3.375 | **0.8107** | +0.069 |

Same features, same model, same data. The random split reports 4.2 points less
error than the backtest, and the backtest is the only one of the three that
resembles a forecast: every row it scores was predicted from days before it.

Then the leak, which is the part worth remembering:

| feature set | random split | rolling-origin backtest |
| --- | --- | --- |
| history only | 0.7692 | 0.8107 |
| centred rolling window (uses days after the target) | 0.5385 | 0.5013 |
| the target day's own value as a feature | **0.0134** | **0.0221** |

Both splits call the peeking feature an enormous improvement. Neither one can
tell you it is not a forecast, because the numbers are real, the model is the
same, and the arithmetic is right. A split controls what the model has seen; it
does not control whether the row could have been built at 6am on the day you are
forecasting.

The rule that follows, and the reason the retail forecast I published used a
backtest: **choose the split for the story you are telling, and audit the
features for whether the story is true.** The backtest caught the 4-point
flattery; only a feature-by-feature check would have caught the 80-point one.

## What it does not do

- One dataset, one model family, one horizon of 14 days. The 4-point gap is this
  data, not a law; a series with a stronger weekly pattern would show a wider one.
- The features are deliberately small: seven rolling summaries, a weekday flag and
  a days-since-sale count. No promotions, no holidays, no stock-outs, because the
  export does not carry them.
- The leaked sets exist to be wrong. They are in the repo as a test, not as an
  option anyone should run in production.

## Dashboard

`docs/index.html` is generated from `reports/metrics.json` by `python -m src.run`,
so the page cannot drift from the numbers. It is published at
https://fahm12.github.io/forecast-split-audit/

## How to run

```bash
python -m src.run      # features, three splits, two leaks, reports/metrics.json, docs/index.html
python -m pytest -q    # 13 tests
```

The tests worth naming: `tests/test_features.py` changes a target day's value and
asserts the honest features do not move, `tests/test_protocols.py` asserts the
backtest never trains on the future of a row it scores, and
`tests/test_metrics.py` pins the two findings above so a later change cannot
quietly make them untrue.

## Files

```
src/data.py       the panel: 60 SKUs x 73 days
src/features.py   history-only rows, plus the two leaked variants
src/protocols.py  random split, last block, rolling origin
src/run.py        fit, score, write reports/metrics.json
src/dashboard.py  render docs/index.html from the metrics
```

## بالعربي

نفس النموذج ونفس البيانات، والفرق الوحيد هو طريقة تقسيم الصفوف. التقسيم العشوائي
يعطي WAPE 0.769، والتقسيم الزمني (backtest) يعطي 0.811. أي أن التقسيم العشوائي
يجمّل الرقم بأربع نقاط، وهو التقسيم الوحيد الذي لا يشبه أي تنبؤ حقيقي.

الأهم: لو أضفت ميزة تقرأ يوم التنبؤ نفسه، فالتقسيمان معًا يقولان إن النموذج صار
ممتازًا (0.013 و0.022). التقسيم يضبط ما رآه النموذج، ولا يضبط إن كانت الميزة
ممكنة أصلًا في لحظة التنبؤ. لذلك: اختر التقسيم الزمني، وراجع الميزات واحدة واحدة.

البيانات هي نفس التصدير المجهول المنشور في مستودع retail-sales-forecasting:
60 صنفًا على 73 يومًا. 13 اختبارًا، منها اختبار يغيّر قيمة يوم التنبؤ ويتأكد أن
الميزات النظيفة لا تتغير، واختبار يثبت أن التقسيم لا يكشف الميزة التي تغش.
