"""Deterministic synthetic CRM export, using Salesforce object and field names."""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

STAGES = ["Prospecting", "Qualification", "Proposal/Price Quote", "Negotiation/Review"]
ADVANCE = [0.72, 0.62, 0.68, 0.58]  # chance of leaving each stage forwards
SOURCES = {"Web": 0.9, "Partner Referral": 1.2, "Trade Show": 1.0, "Cold Call": 0.75}
OWNERS = ["Ana", "Bruno", "Carla", "Diego"]
INDUSTRIES = ["Manufacturing", "Retail", "Healthcare", "Technology"]


def generate(out: Path, n: int = 600, seed: int = 7, today: date = date(2026, 12, 1)) -> None:
    rng = random.Random(seed)
    accounts = [
        {"Id": f"001{i:012d}", "Name": f"Account {i:03d}", "Industry": rng.choice(INDUSTRIES)}
        for i in range(max(n // 5, 1))
    ]
    opportunities, history = [], []
    for i in range(n):
        opp_id = f"006{i:012d}"
        source = rng.choice(list(SOURCES))
        created = day = today - timedelta(days=rng.randint(5, 540))
        stage, closed = STAGES[0], None
        history.append((opp_id, stage, day))
        for position, chance in enumerate(ADVANCE):
            day += timedelta(days=max(1, round(rng.expovariate(1 / 16))))
            if day > today:
                break  # still sitting in the current stage
            if rng.random() > min(chance * SOURCES[source], 0.97):
                stage = "Closed Lost"
            elif position == len(STAGES) - 1:
                stage = "Closed Won"
            else:
                stage = STAGES[position + 1]
            history.append((opp_id, stage, day))
            if stage.startswith("Closed"):
                closed = day
                break
        opportunities.append(
            {
                "Id": opp_id,
                "AccountId": rng.choice(accounts)["Id"],
                "OwnerName": rng.choice(OWNERS),
                "LeadSource": source,
                "StageName": stage,
                "Amount": round(rng.lognormvariate(9.8, 0.7), 2),
                "CreatedDate": created.isoformat(),
                "CloseDate": (closed or today + timedelta(days=rng.randint(-20, 90))).isoformat(),
            }
        )
    out.mkdir(parents=True, exist_ok=True)
    _write(out / "Account.csv", accounts)
    _write(out / "Opportunity.csv", opportunities)
    _write(
        out / "OpportunityHistory.csv",
        [{"OpportunityId": o, "StageName": s, "CreatedDate": d.isoformat()} for o, s, d in history],
    )


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
