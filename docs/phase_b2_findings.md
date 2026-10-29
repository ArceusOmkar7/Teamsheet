# Phase B2 findings

Running record of the pre-registered experiments planned in
[domain_knowledge.md](domain_knowledge.md). Each experiment has a spec committed
before it ran (`experiments/b2/preregistered/`) and a generated report
(`experiments/b2/results/`). The pinned live-evaluation files are unchanged by all of them; the production
model and canonical benchmark changed only after b2-09 and b2-16, by user decision.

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
| b2-06 | Do TabPFN v2 or TabM beat the production GBDT ensemble on its own 61 features? (2021/22-2024/25) | TabPFN v2 -0.0104 [-0.0206, +0.0002]; TabM +0.0172 [+0.0079, +0.0268] (n = 1,520) | GBDT ensemble stays (no CI below 0). All three learners trail the one-covariate odds Elo: GBDT +0.0293 [+0.0146, +0.0446], TabPFN v2 +0.0188 [+0.0046, +0.0342]. TabPFN v3.5 waits for the Prior Labs licence login |
| b2-07 | Should odds-derived Elo replace the goal-margin Elo in the production features? (2021/22-2024/25) | Swap -0.0066 [-0.0122, -0.0008]; adding it instead -0.0066 [-0.0115, -0.0019] (n = 1,520) | Odds Elo replaces the result Elo in the production feature set; the production retrain and live odds-Elo pipeline are a separate step. The odds-Elo logit alone still beats the improved ensemble by 0.023 [0.011, 0.036], and by 0.013 [0.004, 0.023] when trained on the same 2020/21+ seasons |
| b2-08 | Does a Poisson score matrix with fitted draw inflation, driven by odds Elo, beat the multinomial odds-Elo logit? | -0.0035 [-0.0050, -0.0019] (n = 5,700); inflation vs plain Poisson -0.0001 [-0.0017, +0.0015] | Score matrix becomes the default B2 rating model and the candidate replacement for production `draw_alpha`. The gain is the score structure, not the draw term: inflation only moves the mean draw forecast from 0.229 to 0.251 (observed 0.240). Fitted inflation fell from about 0.2 in the early 2010s to 0.08 |
| b2-06b | Does TabPFN v3.5 beat the GBDT ensemble on the 61 features? | -0.0101 [-0.0167, -0.0034] (n = 1,520); ties v2 (+0.0003) | v3.5 is the best learner on the 61 features (3.4 s, 5.0 GB VRAM), but +0.0199 [+0.0071, +0.0339] behind the odds-Elo score matrix, so production does not use it |
| b2-09 | Production match model: odds-Elo score matrix or odds-Elo GBDT ensemble? (2021/22-2024/25) | Score matrix -0.0234 [-0.0358, -0.0119] (n = 1,520); against the current production recipe -0.0300 [-0.0445, -0.0164] | The odds-Elo score matrix becomes the production match model (`src/models/score_model.py`). It is still +0.0091 [+0.0034, +0.0150] behind Bet365 pre-closing |
| b2-10 | Do match importance or a no-crowd term add to the odds-Elo score model? | Importance -0.0005 [-0.0014, +0.0002]; no-crowd +0.0002 [-0.0000, +0.0004] (n = 5,700) | Neither added. Even in 2020/21 alone the no-crowd term is worse (1.0266 vs 1.0256): the odds behind the rating already priced empty stadiums |
| b2-11 | Do league rest or a referee home-bias term add to the odds-Elo score model? | Rest +0.0003 [+0.0000, +0.0006]; referee +0.0004 [-0.0003, +0.0010] (n = 5,700) | Neither added. European midweek fixtures could not be tested (no source) |
| b2-11b | Does kick-off weather add? (2021/22-2024/25) | +0.0041 [+0.0005, +0.0083] (n = 1,520) | Not added: observed weather makes forecasts worse |
| b2-12 | Do fitted player ratings (ridge plus-minus on xG) for the confirmed or expected XI add? (2022/23-2024/25) | Confirmed XI +0.0012 [-0.0019, +0.0040]; expected XI +0.0013 [-0.0033, +0.0055] (n = 1,140) | Neither added. Ratings refit only between seasons on one to four seasons of line-ups |
| b2-13 | Does an 8-d autoencoder code of the 61 features plus odds Elo add to the odds-Elo score model? (2021/22-2024/25) | +0.0014 [-0.0052, +0.0085] vs the same score model trained from 2020/21 (n = 1,520); PCA control +0.0011 [-0.0049, +0.0070] | Not added. The non-linear code ties PCA (+0.0004 [-0.0021, +0.0031]); a logit on the 8-d code alone ties the GBDT ensemble on the raw 61 (+0.0059 [-0.0034, +0.0164]) and trails odds Elo alone (+0.0259 [+0.0124, +0.0401]) |
| b2-13b | Do latent size 2/4/16, dropout or batch norm make the autoencoder code add? (2021/22-2024/25) | Best: latent 2 -0.0016 [-0.0046, +0.0017]; latent 4 +0.0005; latent 16 +0.0033; dropout, batch norm and both +0.0021 to +0.0022 (n = 1,520) | None added; autoencoder line closed. Every CI includes 0 |
| b2-14 | Does TabNet (nine variants: 61 features, 61 plus odds Elo with one setting changed per variant, Elo alone) beat the odds-Elo score model? (2021/22-2024/25) | Best: Elo-only TabNet trained from 2007/08 +0.0053 [+0.0005, +0.0101]; best on the 62 features (5-seed mean) +0.0346 [+0.0224, +0.0476]; single-seed variants +0.089 to +0.108 (n = 1,520) | Not used; TabNet line closed. Every CI lies above 0. Single-seed TabNet is unstable on 304-1,140 rows: averaging 5 seeds gains -0.0545 [-0.0692, -0.0406]. Elo-only TabNet beats both GBDT ensembles (-0.0247 vs `gbdt_ensemble`) but not the odds-Elo logit (+0.0046 [-0.0007, +0.0100]) |
| b2-15 | With the 14 redundant features removed (the 61 have rank 54; 47 kept), does TabNet on the 47 plus odds Elo, or on an autoencoder/PCA code of them, add to the odds-Elo score model? (2021/22-2024/25) | Score model plus latent-2 code -0.0013 [-0.0051, +0.0031]; latent-8 +0.0017 [-0.0036, +0.0070]; TabNet on code plus odds Elo +0.0129 to +0.0154 (AE), +0.0198 (PCA); TabNet on the 47 plus odds Elo +0.0359 [+0.0250, +0.0475] (n = 1,520) | None added; autoencoder-plus-TabNet line closed. Removing the redundant features changes nothing measurable: TabNet +0.0078 [-0.0006, +0.0161], autoencoder code in the score model +0.0003 (latent 8 and 2). A 2-8-d code helps TabNet a lot (-0.0205 to -0.0230 vs TabNet on the 47 directly) but still leaves it behind the score model on odds Elo alone |
| b2-16 | Do Football-Data match statistics from 2005/06 (16 last-10-match form columns, or an Elo driven by shots-on-target share) add to the odds-Elo score model? | Shots-on-target Elo -0.0013 [-0.0025, -0.0001]; form +0.0023 [-0.0002, +0.0048] (n = 5,700) | Shots-on-target Elo meets the registered rule; the user adopted it as part of the production score model on 29 Oct (2025/26 benchmark 1.0201 vs 1.0217). The gain is small: better in 12 of 15 seasons, and a post-hoc Bonferroni 97.5% interval for the two primaries reaches +0.0001. Retrospective 2025/26 -0.0016 [-0.0070, +0.0040]. Statistics alone trail the odds Elo (SoT Elo +0.0087, form +0.0214); with them TabNet moves -0.0013 [-0.0044, +0.0018] and stays behind the score model |
| b2-17 | Do FotMob team xG or xG-on-target (xGOT) Elo ratings add to the production score model (odds Elo + shots-on-target Elo)? (2022/23-2024/25; every model trained from 2021/22) | xG Elo -0.0021 [-0.0092, +0.0051]; xGOT Elo +0.0015 [+0.0002, +0.0029] vs the production covariates on the same window (n = 1,140) | Neither added; production unchanged. The xG Elo alone was the best non-market model on the development folds (0.9544; -0.0090 [-0.0195, +0.0015] vs the same-window reference, -0.0021 [-0.0122, +0.0075] vs production) but did not repeat on the 2025/26 retrospective (+0.0040 [-0.0080, +0.0158]). xGOT alone is worse than xG alone (-0.0110 [-0.0190, -0.0028] in favour of xG). Short window: 3 folds |
| b2-18 | Do fixed combinations (one Elo with an equal-weight target of odds, shots-on-target share, FotMob xG and xGOT; an equal-weight mean of standardised ratings; equal-weight pools of production and the FotMob xG model) or a non-penalty xG Elo beat the production score model? (2022/23-2024/25; designed after b2-17's results were seen) | Combined Elo -0.0070 [-0.0140, -0.0001] and rating mean -0.0086 [-0.0152, -0.0022] vs the same-window reference, but -0.0002 [-0.0068, +0.0068] and -0.0018 [-0.0077, +0.0044] vs production; pools -0.0043 [-0.0094, +0.0005] and -0.0042 [-0.0094, +0.0006] vs production; npxG Elo -0.0022 [-0.0090, +0.0043] (n = 1,140) | Production unchanged. The combined Elo and the rating mean meet the registered rule for a prospective 2026/27 check, but the retrospective 2025/26 does not support them (+0.0044 and +0.0022 vs production; pools +0.0005 to +0.0007; production 1.0201 is the best non-market model there). Their development win is mostly over a weak reference trained only from 2021/22. Removing penalties does not help the FotMob rating (+0.0016 [-0.0017, +0.0050]) |
| b2-19 | Does an equal-weight committee of seven score models (production plus the b2-17/b2-18 FotMob and combined-rating models), or the production model bagged over 50 bootstrap resamples, beat the production score model? (2022/23-2024/25) | Committee -0.0008 [-0.0066, +0.0051] (linear), -0.0007 [-0.0065, +0.0052] (geometric); bagging -0.0001 [-0.0002, +0.0001] (n = 1,140) | Production unchanged; averaging line closed. The seven-model committee is worse than the two-model pool of production and the FotMob xG model (+0.0035 [+0.0007, +0.0063]): its extra members are correlated and some are weak (xGOT). Bagging changes the low-variance Poisson GLM almost not at all. Retrospective 2025/26: committee +0.0035, bagging -0.0002 [-0.0007, +0.0003] vs production |
| b2-20 | Do all-competition fixture congestion (rest days, non-league matches in the last 14 days, from FotMob form lists), manager tenure (by FotMob coach id) or an expected-XI FotMob rating add to the production score model? (2018/19-2024/25; all trained from 2017/18) | Congestion +0.0005 [-0.0008, +0.0018]; manager +0.0003 [-0.0007, +0.0012]; expected-XI rating +0.0000 [-0.0009, +0.0010]; all three +0.0008 [-0.0010, +0.0028] vs the production covariates on the same window (n = 2,660) | None added; production unchanged. Each is better in only 2-3 of 7 seasons. Retrospective 2025/26 -0.0001 (congestion), +0.0001 (manager), -0.0017 [-0.0043, +0.0011] (expected XI). European and cup congestion, untestable in b2-11, adds nothing measurable either |

## What this says so far

- The pre-closing market is hard to improve with public information: neither
  margin-removal method, the Asian-handicap market, recalibration, any team
  rating (result, odds or xG driven) nor squad market value adds measurable
  value to de-vigged Bet365 pre-closing odds.
- Without odds, the best single covariate tested is an Elo driven by past
  pre-match odds (squad value adds nothing to it), about 0.007 log loss better than a goal-margin Elo, and still
  about 0.011 worse than the pre-closing odds themselves.
- Changing the learner does not fix the production features: on the 61 production
  features TabPFN v2 is at most about 0.01 better than the GBDT ensemble (CI just
  reaches 0), TabM is worse, and all three are 0.019-0.047 behind a logit on the
  odds-derived Elo alone. Costs are small on the local RTX 4060 (warm refit and
  forecast of one season: GBDT 11 s, TabPFN v2 7 s with 3.4 GB VRAM, TabM 36 s on
  CPU; `experiments/b2/results/b2-06-learners-cost.json`). Argmax accuracy,
  descriptive only: Bet365 56.9%, GBDT 55.6%, odds Elo 55.5%, TabPFN v2 55.3%,
  TabM 52.2% (development).
- The production ensemble's 61 features are worth less than one good rating:
  swapping in the odds-derived Elo improves it (b2-07), but a logit on that Elo
  alone is still clearly better on the development folds, so the remaining 58
  features (form, xG form, rest, weather, Expected XI scores) appear to add
  noise rather than information.
- Shot data gives the first added input whose interval lies below zero: an Elo driven by
  each match's shots-on-target share, as a second covariate in the score model,
  gains about 0.001 (b2-16). Rolling form statistics from the same files do not.
- FotMob xG and xGOT ratings (b2-17) add nothing measurable on the three seasons
  their 2020/21 start allows; xGOT, despite pricing shot placement, does worse than xG.
- Combining the ratings without fitted weights (b2-18) does not beat production either:
  the best combinations tie it on development and trail it on the 2025/26 retrospective.
- Averaging more models (a seven-model committee) or bagging the production model (b2-19)
  does not help either: the members share most of their information.
- FotMob context (b2-20) adds nothing: midweek cup and European matches, manager tenure and a
  FotMob-rated expected XI are already priced by the ratings, to within about 0.001 log loss.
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
- Football-Data E0 shots, shots on target and corners, 2005/06-2025/26 (existing
  raw files, no new download): `experiments/b2_match_stats.py` turns them into
  last-10-match form and a shots-on-target Elo (b2-16).
- FotMob team xG and xGOT, 2020/21-2025/26 (`src/data_collection/fotmob_fetcher.py`;
  scraped against FotMob's terms by user decision of 29 October 2026): frozen for b2-17 in
  `data/phase_b/b2/fotmob_xg.csv` by `python -m experiments.b2_fotmob --build`.
