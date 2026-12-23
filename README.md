# Sales funnel analytics on Salesforce-shaped data

[![CI](https://github.com/Kauan-V-Marques/funil-crm-salesforce/actions/workflows/ci.yml/badge.svg)](https://github.com/Kauan-V-Marques/funil-crm-salesforce/actions/workflows/ci.yml)

Answers a sales manager's usual questions from a CRM export: where deals die, which lead sources
close, how long a sale takes, what the open pipeline is worth and which deals are stuck.

Python and SQL (DuckDB). **All data is synthetic.** The project uses the names of Salesforce's
standard objects (`Account`, `Opportunity`, `OpportunityHistory`) but does not connect to an org.

## Run it

```bash
pip install -e .
python -m crm_funnel
```

This generates the sample CSVs in `data/` and writes `out/report.html`. To use other data:

```bash
python -m crm_funnel --input my_export --today 2026-12-01
```

The folder needs `Account.csv`, `Opportunity.csv` and `OpportunityHistory.csv`, with the columns, in
order, listed in `crm_funnel/analytics.py`. `OwnerName` is flattened from Salesforce's `Owner.Name`.

## How each metric is defined

| Metric | Definition |
|---|---|
| Stage conversion | Share of **closed** deals that got at least as far as each stage. Open deals are left out because they may still advance |
| Win rate | Won ÷ (won + lost), by lead source |
| Sales cycle | Median days from creation to close, won deals only. The median resists a few very long deals |
| Weighted pipeline | Open amount × the probability of its stage |
| Stalled deals | Open deals in their stage for longer than 90% of past stays in that stage |

Stage probabilities are in `sql/01_stages.sql`.

## Design decisions

- **History, not the current stage.** A lost deal's current stage is just "Closed Lost". The history
  table shows how far it got, which is what the funnel needs.
- **Bad exports stop the run.** Duplicate ids, orphan records, unknown stages (current or in the
  history), negative amounts and impossible dates raise an error instead of quietly skewing the numbers.
- **SQL in `.sql` files**, one per topic, so the rules can be read without going through Python.

## Tests

`pytest` checks every metric against a six-deal export whose answers were worked out by hand,
confirms that each kind of bad export is rejected and that the generator is reproducible.

License: MIT.
