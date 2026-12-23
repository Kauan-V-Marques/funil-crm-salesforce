"""Metrics are checked against a small export whose answers were worked out by hand."""

from datetime import date

import pytest

from crm_funnel.analytics import DataError, build, rows
from crm_funnel.generate import generate
from crm_funnel.report import render

TODAY = date(2026, 6, 30)
ACCOUNT = "Id,Name,Industry\nA1,Acme <b>,Retail\n"
OPPORTUNITY = """Id,AccountId,OwnerName,LeadSource,StageName,Amount,CreatedDate,CloseDate
W1,A1,Ana,Web,Closed Won,100,2026-01-01,2026-01-31
W2,A1,Ana,Web,Closed Won,300,2026-01-01,2026-01-11
L1,A1,Bia,Web,Closed Lost,50,2026-01-01,2026-01-05
L2,A1,Bia,Partner,Closed Lost,70,2026-01-01,2026-01-20
O1,A1,Bia,Partner,Qualification,1000,2026-01-01,2026-09-01
O2,A1,Bia,Partner,Qualification,400,2026-06-25,2026-09-01
"""
HISTORY = """OpportunityId,StageName,CreatedDate
W1,Prospecting,2026-01-01
W1,Qualification,2026-01-05
W1,Proposal/Price Quote,2026-01-10
W1,Negotiation/Review,2026-01-20
W1,Closed Won,2026-01-31
W2,Prospecting,2026-01-01
W2,Negotiation/Review,2026-01-06
W2,Closed Won,2026-01-11
L1,Prospecting,2026-01-01
L1,Closed Lost,2026-01-05
L2,Prospecting,2026-01-01
L2,Qualification,2026-01-08
L2,Closed Lost,2026-01-20
O1,Prospecting,2026-01-01
O1,Qualification,2026-01-10
O2,Prospecting,2026-06-25
O2,Qualification,2026-06-28
"""


def export(path, opportunity=OPPORTUNITY, history=HISTORY):
    (path / "Account.csv").write_text(ACCOUNT)
    (path / "Opportunity.csv").write_text(opportunity)
    (path / "OpportunityHistory.csv").write_text(history)
    return path


@pytest.fixture
def con(tmp_path):
    return build(export(tmp_path), TODAY)


def test_funnel_counts_closed_deals_and_skipped_stages(con):
    funnel = rows(con, "funnel")
    assert [r["deals"] for r in funnel] == [4, 3, 2, 2, 2]
    assert funnel[0]["step_conversion"] is None
    assert funnel[1]["step_conversion"] == pytest.approx(0.75)
    assert funnel[-1]["total_conversion"] == pytest.approx(0.5)


def test_win_rate_ignores_open_deals(con):
    result = {r["lead_source"]: r for r in rows(con, "win_rate_by_source")}
    assert result["Web"]["win_rate"] == pytest.approx(2 / 3)
    assert (result["Partner"]["win_rate"], result["Partner"]["won_amount"]) == (0, 0)


def test_owner_performance(con):
    ana, bia = rows(con, "owner_performance")
    assert (ana["owner"], ana["won_amount"], ana["median_cycle_days"]) == ("Ana", 400, 20)
    assert (bia["won"], bia["median_cycle_days"]) == (0, None)


def test_weighted_pipeline(con):
    (line,) = rows(con, "pipeline")
    assert (line["deals"], line["amount"], line["weighted_amount"]) == (2, 1400, 350)


def test_stalled_flags_only_the_old_deal(con):
    (deal,) = rows(con, "stalled")
    assert (deal["opp_id"], deal["days_in_stage"]) == ("O1", 171)


def test_amount_change_does_not_restart_the_stage_clock(tmp_path):
    history = HISTORY + "O1,Qualification,2026-06-20\n"
    (deal,) = rows(build(export(tmp_path, history=history), TODAY), "stalled")
    assert (deal["opp_id"], deal["days_in_stage"]) == ("O1", 171)


def test_same_day_changes_follow_the_stage_order(tmp_path):
    history = HISTORY.replace(
        "O2,Prospecting,2026-06-25\nO2,Qualification,2026-06-28\n",
        "O2,Qualification,2026-06-25\nO2,Prospecting,2026-06-25\n",
    )
    con = build(export(tmp_path, history=history), TODAY)
    stays = con.execute(
        "SELECT stage_name, left_on FROM stage_stay WHERE opp_id = 'O2' ORDER BY left_on"
    ).fetchall()
    assert stays == [("Prospecting", date(2026, 6, 25)), ("Qualification", None)]


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("W2,A1,", "W1,A1,", "duplicate opportunity Id: 1"),
        ("L1,A1,", "L1,XX,", "opportunity without account: 1"),
        ("Closed Lost,50", "Dead,50", "unknown stage: 1"),
        ("Closed Lost,50", "Closed Lost,-5", "negative amount: 1"),
        ("O2,A1,", "O9,A1,", "opportunity without history: 1"),
        ("2026-01-05\nL2", "2025-01-05\nL2", "before it was created: 1"),
    ],
)
def test_bad_exports_are_rejected(tmp_path, old, new, message):
    assert old in OPPORTUNITY
    with pytest.raises(DataError, match=message):
        build(export(tmp_path, OPPORTUNITY.replace(old, new, 1)), TODAY)


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("O9,Prospecting,2026-01-01\n", "history without opportunity: 1"),
        (",Prospecting,2026-01-01\n", "history without opportunity: 1"),
        ("O1,Discovery,2026-02-01\n", "unknown stage in history: 1"),
    ],
)
def test_bad_history_is_rejected(tmp_path, line, message):
    with pytest.raises(DataError, match=message):
        build(export(tmp_path, history=HISTORY + line), TODAY)


def test_duplicate_account_is_rejected(tmp_path):
    export(tmp_path)
    (tmp_path / "Account.csv").write_text(ACCOUNT + "A1,Acme again,Retail\n")
    with pytest.raises(DataError, match="duplicate account Id: 1"):
        build(tmp_path, TODAY)


def test_report_escapes_names(con):
    html = render(con)
    assert "Acme &lt;b&gt;" in html and "Acme <b>" not in html


def test_generator_is_deterministic_and_valid(tmp_path):
    first, second = tmp_path / "a", tmp_path / "b"
    generate(first, n=300)
    generate(second, n=300)
    for name in ("Account.csv", "Opportunity.csv", "OpportunityHistory.csv"):
        assert (first / name).read_bytes() == (second / name).read_bytes()
    funnel = rows(build(first, date(2026, 12, 1)), "funnel")
    deals = [r["deals"] for r in funnel]
    assert deals == sorted(deals, reverse=True) and deals[-1] > 0
