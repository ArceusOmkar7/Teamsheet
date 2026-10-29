# Football prediction project

EPL match and player projections, with a FastAPI backend and a React frontend.
Model comparisons and live forecasts carry source and evaluation limitations.

Run everything with `python run.py`. It refreshes every data source (results, odds,
weather, FPL, Understat, history, Transfermarkt, FotMob and an injury snapshot),
rebuilds the fixture cards, then serves the API on :8000 and the app on :5173 until
Ctrl+C. Use `--skip-ingest` to serve the existing data, `--ingest-only` to refresh
without serving, and `--no-browser` to keep the browser closed. Logs go to `data/logs/`.

Start with [the current handoff](docs/HANDOFF.md) for verified status, remaining work
and instructions for continuing in a new chat. Follow `AGENTS.md`, `CLAUDE.md` and
the mandatory projectmem workflow before making changes.

- [Live coverage and prospective evaluation](docs/live_evaluation.md)
- [Player projection contract and recovery](docs/player_projection_recovery.md)
- [Data explorer expansion plan](docs/data_explorer_plan.md)
- [Phase B research findings](docs/phase_b_findings.md)
- [Phase B2 experiments (b2-01 to b2-20)](docs/phase_b2_findings.md)
- [Canonical 2025/26 benchmark](docs/benchmark_2025_2026.md)
- [FotMob source assessment and data](docs/fotmob_source_assessment.md)
- [Domain knowledge review](docs/domain_knowledge.md)
- [Local data setup](docs/DATA_SETUP.md)
- [Design system](DESIGN.md) and [product rules](PRODUCT.md)
- [Working plan](.projectmem/plan.md)
- [Archive of superseded reports](docs/archive/README.md)

Historical reports retain the results and assumptions of their dated experiments.
Use the handoff and live coverage report for operational status. Local datasets,
snapshots and the forecast ledger are gitignored and must be preserved separately.
