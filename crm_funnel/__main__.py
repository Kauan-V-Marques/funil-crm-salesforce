"""Generate sample data (or read an export) and write the HTML report."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from .analytics import build
from .generate import generate
from .report import render


def main() -> None:
    parser = argparse.ArgumentParser(prog="crm_funnel", description=__doc__)
    parser.add_argument("--input", type=Path, help="folder with the three CSV files")
    parser.add_argument("--output", type=Path, default=Path("out/report.html"))
    parser.add_argument("--today", type=date.fromisoformat, default=date(2026, 12, 1))
    args = parser.parse_args()

    source = args.input
    if source is None:
        source = Path("data")
        generate(source, today=args.today)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    html = render(build(source, args.today), synthetic=args.input is None)
    args.output.write_text(html, encoding="utf-8")
    print(f"Report written to {args.output}")


if __name__ == "__main__":
    main()
