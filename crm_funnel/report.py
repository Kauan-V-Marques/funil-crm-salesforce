"""Render the views as one self-contained HTML page."""

from __future__ import annotations

from html import escape

from .analytics import rows

CSS = """
body{font:16px/1.5 system-ui,sans-serif;color:#1c2733;max-width:900px;
margin:2rem auto;padding:0 1rem}
table{border-collapse:collapse;width:100%;margin:.5rem 0 2rem}
th,td{padding:.45rem .6rem;border-bottom:1px solid #d8dee6;text-align:right}
th:first-child,td:first-child{text-align:left}
.bar{background:#1f6feb;height:1.1rem;border-radius:3px}
.wrap{overflow-x:auto}td.chart{width:35%}
"""


def pct(value) -> str:
    return "–" if value is None else f"{value:.0%}"


def money(value) -> str:
    return f"{value:,.0f}"


def table(headers: list[str], body: list[list]) -> str:
    head = "".join(f"<th>{escape(h)}</th>" for h in headers)
    lines = "".join(
        "<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in line) + "</tr>"
        for line in body
    )
    return f'<div class="wrap"><table><tr>{head}</tr>{lines}</table></div>'


def funnel_table(data: list[dict]) -> str:
    lines = "".join(
        f"<tr><td>{escape(r['stage_name'])}</td><td class='chart'><div class='bar' "
        f"style='width:{(r['total_conversion'] or 0) * 100:.1f}%'></div></td>"
        f"<td>{r['deals']}</td><td>{pct(r['step_conversion'])}</td>"
        f"<td>{pct(r['total_conversion'])}</td></tr>"
        for r in data
    )
    return (
        "<div class='wrap'><table><tr><th>Stage</th><th></th><th>Deals</th>"
        f"<th>From previous</th><th>From start</th></tr>{lines}</table></div>"
    )


def render(con, synthetic: bool = False) -> str:
    note = "Synthetic data. " if synthetic else ""
    source = [
        [r["lead_source"], r["won"], r["closed"], pct(r["win_rate"]), money(r["won_amount"])]
        for r in rows(con, "win_rate_by_source")
    ]
    owners = [
        [
            r["owner"],
            r["won"],
            money(r["won_amount"]),
            "–" if r["median_cycle_days"] is None else f"{r['median_cycle_days']:.0f}",
        ]
        for r in rows(con, "owner_performance")
    ]
    pipeline = [
        [r["stage_name"], r["deals"], money(r["amount"]), money(r["weighted_amount"])]
        for r in rows(con, "pipeline")
    ]
    stalled = [
        [r["account"], r["owner"], r["stage_name"], money(r["amount"]), r["days_in_stage"]]
        for r in rows(con, "stalled")[:10]
    ]
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Sales funnel report</title><style>{CSS}</style>
<h1>Sales funnel report</h1>
<p>{note}Conversion uses closed deals only.</p>
<h2>Conversion by stage</h2>{funnel_table(rows(con, "funnel"))}
<h2>Win rate by lead source</h2>
{table(["Source", "Won", "Closed", "Win rate", "Won amount"], source)}
<h2>Sales reps</h2>
{table(["Rep", "Won", "Won amount", "Median cycle (days)"], owners)}
<h2>Open pipeline</h2>
{table(["Stage", "Deals", "Amount", "Weighted amount"], pipeline)}
<h2>Largest stalled deals</h2>
{table(["Account", "Rep", "Stage", "Amount", "Days in stage"], stalled)}
</html>
"""
