"""Load the CSV export into DuckDB, validate it and create the analytics views."""

from __future__ import annotations

from datetime import date
from importlib.resources import files
from pathlib import Path

import duckdb

TABLES = {
    "Account": {"Id": "VARCHAR", "Name": "VARCHAR", "Industry": "VARCHAR"},
    "Opportunity": {
        "Id": "VARCHAR",
        "AccountId": "VARCHAR",
        "OwnerName": "VARCHAR",
        "LeadSource": "VARCHAR",
        "StageName": "VARCHAR",
        "Amount": "DOUBLE",
        "CreatedDate": "DATE",
        "CloseDate": "DATE",
    },
    "OpportunityHistory": {
        "OpportunityId": "VARCHAR",
        "StageName": "VARCHAR",
        "CreatedDate": "DATE",
    },
}

CHECKS = {
    "duplicate opportunity Id": "SELECT Id FROM Opportunity GROUP BY 1 HAVING count(*) > 1",
    "opportunity without account": """SELECT o.Id FROM Opportunity o
        LEFT JOIN Account a ON a.Id = o.AccountId WHERE a.Id IS NULL""",
    "unknown stage": """SELECT Id FROM Opportunity
        WHERE StageName NOT IN (SELECT stage_name FROM stage) OR StageName IS NULL""",
    "missing or negative amount": "SELECT Id FROM Opportunity WHERE Amount IS NULL OR Amount < 0",
    "opportunity without history": """SELECT Id FROM Opportunity
        WHERE Id NOT IN (SELECT OpportunityId FROM OpportunityHistory)""",
    "duplicate account Id": "SELECT Id FROM Account GROUP BY 1 HAVING count(*) > 1",
    "history without opportunity": """SELECT h.OpportunityId FROM OpportunityHistory h
        LEFT JOIN Opportunity o ON o.Id = h.OpportunityId WHERE o.Id IS NULL""",
    "unknown stage in history": """SELECT OpportunityId FROM OpportunityHistory
        WHERE StageName NOT IN (SELECT stage_name FROM stage) OR StageName IS NULL""",
    "won or lost before it was created": """SELECT Id FROM Opportunity
        WHERE StageName LIKE 'Closed%' AND CloseDate < CreatedDate""",
}


class DataError(ValueError):
    """Raised when the export violates a data quality rule."""


def build(source: Path, today: date) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    for table, columns in TABLES.items():
        spec = ", ".join(f"{name} {kind}" for name, kind in columns.items())
        con.execute(f"CREATE TABLE {table} ({spec})")
        con.execute(f"COPY {table} FROM '{(source / table).as_posix()}.csv' (HEADER)")
    con.execute("SET VARIABLE today = ?::DATE", [today])
    scripts = sorted(files("crm_funnel").joinpath("sql").iterdir(), key=lambda f: f.name)
    for script in scripts:
        con.execute(script.read_text(encoding="utf-8"))
    problems = {name: len(con.execute(sql).fetchall()) for name, sql in CHECKS.items()}
    found = [f"{name}: {count}" for name, count in problems.items() if count]
    if found:
        raise DataError("; ".join(found))
    return con


def rows(con, view: str) -> list[dict]:
    result = con.execute(f"SELECT * FROM {view}")
    names = [column[0] for column in result.description]
    return [dict(zip(names, row, strict=True)) for row in result.fetchall()]
