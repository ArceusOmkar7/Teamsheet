# Phase B2 findings

Running record of the pre-registered experiments planned in
[domain_knowledge.md](domain_knowledge.md). Each experiment has a spec committed
before it ran (`experiments/b2/preregistered/`) and a generated report
(`experiments/b2/results/`). The production model, the canonical benchmark and
the pinned live-evaluation files are unchanged by all of them.

## How every experiment is scored

- `python -m experiments.b2_harness <id> --stage development|retrospective`.
- Development folds: each season 2010/11 to 2024/25 is forecast by models that
  see only earlier seasons (expanding window over the 2005/06+ history).
- Metric: log loss (primary) and RPS. Paired differences use a 2,000-resample
  calendar-week block bootstrap; 95% intervals are unadjusted for multiple
  comparisons.
- Leak probe: outcomes from mid-season onward are overwritten with all-home and
  then all-away wins; earlier forecasts must not change. Every candidate so far
  passed with a maximum change of 0.
- 2025/26 was inspected by earlier audits, so it is a descriptive retrospective
  only and never changes a decision.

## Results

Negative differences favour the first-named forecaster.

| Spec | Question | Primary result (development, log loss) | Decision |
|---|---|---|---|
| b2-01a | Does Shin or power de-vigging beat proportional? | Within ±0.0002 for every odds source; all CIs include 0 (n = 5,700; closing and averages n = 2,280) | Proportional stays; Shin for average closing (by 0.000013) |
| b2-01b | Do Asian-handicap + over/under odds give better 1X2 than de-vigged 1X2 from the same bookmakers? | +0.0006 [-0.0003, +0.0017] (n = 5,690) | De-vigged 1X2 stays the market prior |
| b2-02 | Does Elo add information to Bet365 pre-closing odds? | Stack with Elo minus market-only stack: +0.0003 [-0.0001, +0.0006] | No added value. Recalibrating the market from earlier seasons hurts (+0.0013 [+0.0001, +0.0024]), so added value is measured with the market anchored |
| b2-03 | Do pi-ratings or odds-derived Elo beat the goal-margin Elo? | Odds Elo -0.0066 [-0.0108, -0.0028]; pi-ratings +0.0001 [-0.0034, +0.0037] | Odds Elo becomes the default rating covariate. No rating adds information to pre-closing odds (anchored stacks, all CIs include 0) |
| b2-04 | Does Transfermarkt squad value add to odds-derived Elo? | +0.0002 [-0.0006, +0.0010]; value alone +0.0153 [+0.0101, +0.0205] worse than odds Elo | Not added. Exploratory only: first six match dates -0.0013 (SE 0.0019), promoted-club matches +0.0000 (SE 0.0009) |
| b2-05 | Does an xG-driven Elo add to odds-derived Elo? (2017/18-2024/25) | -0.0006 [-0.0026, +0.0014] (n = 3,040); xG Elo alone +0.0011 [-0.0035, +0.0060] vs odds Elo | Not added; odds Elo stays the default. An xG rating alone matches one built on past odds |

## What this says so far

- The pre-closing market is hard to improve with public information: neither
  margin-removal method, the Asian-handicap market, recalibration, any team
  rating (result, odds or xG driven) nor squad market value adds measurable
  value to de-vigged Bet365 pre-closing odds.
- Without odds, the best single covariate tested is an Elo driven by past
  pre-match odds (squad value adds nothing to it), about 0.007 log loss better than a goal-margin Elo, and still
  about 0.011 worse than the pre-closing odds themselves.
- Published claims that did not replicate here: proportional de-vigging as a
  practical handicap for log loss (Buchdahl measured betting yield), pi-ratings
  outperforming Elo, and an AH-based improvement for 1X2 log loss (Hegarty &
  Whelan measured payout calibration, not 1X2 scores).

## Data added for B2

- `data/phase_b/b2/markets.csv` (`python -m experiments.b2_markets`): average
  1X2, Asian-handicap and over/under odds, 2005/06-2025/26, harmonised across
  the BetBrain (to 2018/19) and Oddsportal (from 2019/20) providers.
- `data/raw/transfermarkt/` (`python -m src.data_collection.transfermarkt_fetcher`):
  clubs, squads, dated player values and transfers, 2005/06-2026/27, from the
  dcaribou CC0 snapshot plus scraping (user decision of 27 October 2026; the
  Transfermarkt terms forbid scraping and ML use). `src/features/squad_value.py`
  turns them into point-in-time squad values.
