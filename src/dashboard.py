"""Write docs/index.html: the measured numbers, no chart library."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ROWS = [
    ("random", "Random 80/20 split of every (SKU, day) row", "protocols"),
    ("last_block", "Last 14 days of every SKU held out", "protocols"),
    ("rolling_origin", "Rolling-origin backtest, 2 folds of 14 days", "protocols"),
    ("centred_window_random", "Centred rolling window (needs tomorrow), random split", "leak"),
    ("centred_window_backtest", "Centred rolling window (needs tomorrow), backtest", "leak"),
    ("target_feature_random", "The target day's own value as a feature, random split", "leak"),
    ("target_feature_backtest", "The target day's own value as a feature, backtest", "leak"),
]


def render(metrics: dict) -> str:
    bars = []
    table = []
    for key, label, group in ROWS:
        block = metrics[group][key]
        wape = block["wape"]
        width = max(2, min(100, round(wape * 100)))
        leaky = group == "leak"
        bars.append(
            f'<div class="bar-row"><div class="bar-label">{label}</div>'
            f'<div class="bar-track"><div class="bar-fill{" leak" if leaky else ""}" '
            f'style="width:{width}%"></div></div>'
            f'<div class="bar-value">{wape:.3f}</div></div>')
        table.append(
            f"<tr><td>{label}</td><td class='num'>{block['rows']}</td>"
            f"<td class='num'>{block['mae']:.3f}</td><td class='num'>{wape:.4f}</td>"
            f"<td class='num'>{block['bias']:+.3f}</td></tr>")

    data = metrics["dataset"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>How much does a split flatter a demand forecast?</title>
<style>
  :root {{ --ink:#16181d; --muted:#5f6673; --line:#e3e4e8; --bg:#f6f6f4; --card:#fff;
          --accent:#0f766e; --leak:#b45309; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
         font:16px/1.55 "Segoe UI", system-ui, sans-serif; }}
  .wrap {{ max-width:880px; margin:0 auto; padding:44px 20px 64px; }}
  h1 {{ font-size:29px; line-height:1.25; margin:0 0 12px; letter-spacing:-.2px; }}
  .lede {{ color:var(--muted); max-width:64ch; margin:0 0 26px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:22px; }}
  h2 {{ font-size:16px; margin:0 0 16px; letter-spacing:.3px; text-transform:uppercase; color:var(--muted); }}
  .bar-row {{ display:grid; grid-template-columns:1fr 190px 58px; gap:12px; align-items:center;
              padding:7px 0; border-bottom:1px solid #f0f0ee; }}
  .bar-row:last-child {{ border-bottom:0; }}
  .bar-label {{ font-size:14px; }}
  .bar-track {{ height:12px; background:#eceef1; border-radius:6px; overflow:hidden; }}
  .bar-fill {{ height:100%; background:var(--accent); border-radius:6px; }}
  .bar-fill.leak {{ background:var(--leak); }}
  .bar-value {{ font-size:14px; font-variant-numeric:tabular-nums; text-align:right; color:var(--muted); }}
  table {{ width:100%; border-collapse:collapse; margin-top:26px; background:var(--card);
           border:1px solid var(--line); border-radius:14px; overflow:hidden; font-size:14px; }}
  th, td {{ text-align:left; padding:10px 14px; border-bottom:1px solid var(--line); }}
  th {{ background:#fbfbfa; color:var(--muted); font-weight:600; font-size:13px; }}
  td.num {{ font-variant-numeric:tabular-nums; }}
  tr:last-child td {{ border-bottom:0; }}
  .note {{ margin-top:24px; color:var(--muted); font-size:15px; }}
  .key {{ display:flex; gap:18px; margin-top:14px; font-size:14px; color:var(--muted); }}
  .swatch {{ display:inline-block; width:12px; height:12px; border-radius:3px; margin-right:6px; }}
  footer {{ margin-top:32px; color:var(--muted); font-size:14px; }}
  a {{ color:var(--accent); }}
</style>
</head>
<body>
<div class="wrap">
  <h1>How much does a split flatter a demand forecast?</h1>
  <p class="lede">One gradient-boosted model, one dataset, {data['skus']} SKUs over {data['days']} days.
  The only thing that changes between the rows below is how the rows are split, and whether the
  features could exist at the moment of the forecast. Lower WAPE looks better.</p>

  <div class="card">
    <h2>WAPE by split and by feature set</h2>
    {''.join(bars)}
    <div class="key">
      <span><span class="swatch" style="background:#0f766e"></span>features built from history only</span>
      <span><span class="swatch" style="background:#b45309"></span>features that use days after the target</span>
    </div>
  </div>

  <table>
    <thead><tr><th>Split</th><th class="num">rows</th><th class="num">MAE</th>
    <th class="num">WAPE</th><th class="num">bias</th></tr></thead>
    <tbody>{''.join(table)}</tbody>
  </table>

  <p class="note">The honest feature set moves by four points between a random split and a backtest.
  A feature that needs tomorrow moves the number by eighty, and both splits report it as an improvement.
  A split is not a leak detector; building the features at the forecast origin is.</p>

  <footer>Numbers regenerated by <code>python -m src.run</code> from
  <code>data/daily_units.csv</code>. Code: <a href="https://github.com/Fahm12/forecast-split-audit">github.com/Fahm12/forecast-split-audit</a>.</footer>
</div>
</body>
</html>
"""


def main() -> None:
    metrics = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8"))
    (ROOT / "docs" / "index.html").write_text(render(metrics), encoding="utf-8")
    print("wrote docs/index.html")


if __name__ == "__main__":
    main()
