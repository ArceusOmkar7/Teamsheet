# Domain knowledge: what predicts a Premier League match

Research pass of 27 October 2026, written before any new modelling work. It
collects what the literature, the market, competitor products and practitioner
forums say about forecasting 1X2 probabilities, and maps it onto this project.

**Evidence grades.** Every claim carries one:

- **A** - primary source opened and the result (with numbers) read in full text.
- **B** - primary abstract or official methodology page read; full text not read.
- **C** - search-result snippet or unaudited practitioner self-report. Treat as a
  lead to verify, never as a finding.

Sources behind bot checks (Sage, Princeton, ClubElo, Significance, UCD) were
not worked around; the user cleared the checks in their browser and those pages
were then read normally. Sage itself is paywalled; Arntzen & Hvattum was read
from the authors' open accepted manuscript.

## 1. The scorecard: the market is the bar

| Claim | Grade | Source |
|---|---|---|
| Pre-match odds carry more information than the match result itself: odds > Elo built from past odds > Elo from goals > Elo from results, each step highly significant (≈15,000 matches, 2007/08-2016/17, log likelihood, paired t-tests) | A | Wunderlich & Memmert 2018, PLoS ONE 13(6) e0198668 |
| The 2017 Soccer Prediction Challenge winner (XGBoost on pi-ratings, test RPS 0.2063) was "completely dominated" by Bet365 on 22,000 matches 2008-2015 | A | Hubáček et al. 2019, Machine Learning 108:29-47 |
| Pinnacle closing odds, de-vigged, are near-fair: blind level stakes on 136,876 matches yield +0.10% (margin proportional to odds) or +0.07% (log method) | A | Buchdahl, *Wisdom of the Crowd* (football-data.co.uk PDF) |
| Closing odds are more accurate than opening odds; >60% of price movement happens on match day, 25% in the last two hours; margin falls 2.81% → 2.03% | A | Albertsen, CBS MSc thesis |
| Commercial predictors use the market as an input: Opta's match model "uses betting market odds and the Opta Power Rankings" | B | theanalyst.com/articles/opta-football-predictions |
| A practitioner's player-level model got within "a couple of percent" of the sharp close by log loss; a blend test gave the model zero weight against the market; even perfect-hindsight team news added nothing exploitable in league football | C | r/algobetting 1v7ye37 |

**Implication.** Every model and feature here is judged by paired log-loss/RPS
difference against de-vigged *closing* odds on walk-forward folds (the existing
`docs/benchmark_2025_2026.md` standard). Matching the market is a realistic
target. Beating Pinnacle's close is not, and a result that appears to do so is
first a leakage suspect (practitioners' most common failure, r/algobetting
1rr58y9, grade C).

### De-vigging

- Equal (proportional) normalisation ignores the favourite-longshot bias and
  over-prices longshots: yield −0.56% vs +0.10%/+0.07%/−0.20% for the
  proportional-to-odds, logarithmic and odds-ratio methods (A, Buchdahl).
- Shin's model gives more accurate probabilities than basic normalisation
  (C, Štrumbelj 2014 IJF snippet).
- The favourite-longshot bias in EPL odds shows for exact scores but is "not
  generally present for match results" (C, Reade 2020 snippet); a home-favourite
  bias for home wins priced above 75% is reported on one no-limit book (A, CBS).
- On more than 80,000 European matches the traditional 1X2 market shows a strong
  favourite-longshot bias, while probabilities mapped from **Asian handicap**
  odds (with a modelled refund probability) show no such bias, are unbiased
  estimates of win rates, and their implied loss rates match realised losses.
  The AH market's low-margin, "winners welcome" books attract professional
  syndicates (A, Hegarty & Whelan 2023, UCD WP23/05). football-data.co.uk files,
  already ingested here, carry AH lines and prices, so an AH-derived probability
  is a candidate for the sharpest market prior and benchmark. **Caveat (full
  text read 27 Oct):** their mapping yields probabilities of the *handicap*
  outcomes (strong side covers, refund, weak side covers), with the refund
  probability fixed at its historical average per line type; it never separates
  the draw from an away win. A 1X2 forecast from the AH market needs a second
  market (e.g. over/under 2.5, also in the files every season) or a score model.
  **Tested here (b2-01b, pre-registered, 27 Oct):** 1X2 implied jointly by AH and
  over/under 2.5 average odds (equal-payout adaptation with a Dixon-Coles score
  model, rho fitted on earlier seasons) scores the same as de-vigged 1X2 odds
  from the same bookmakers: +0.0006 log loss [-0.0003, +0.0017] over 5,690
  matches, 2010/11-2024/25; at closing +0.0003 [-0.0006, +0.0011]. The 1X2
  favourite-longshot bias does not cost measurable log loss in EPL averages,
  so de-vigged 1X2 stays the market prior
  (`experiments/b2/results/b2-01b-ah-ou_development.md`).

This project currently normalises proportionally (`src/models/benchmark.py`).
**Tested here (b2-01a, pre-registered, 27 Oct):** on 5,700 EPL matches
2010/11-2024/25 (closing and market-average odds: 2,280 from 2019/20), Shin and
power de-vigging change log loss and RPS by at most 0.0002 against proportional,
with every paired 95% interval including zero. Buchdahl's ranking is about
betting yield, which is sensitive to longshot pricing; probability-scoring
metrics barely move. Proportional stays the default
(`experiments/b2/results/b2-01a-devig_development.md`).

## 2. Estimating team strength

| Finding | Grade | Source |
|---|---|---|
| Goal difference rates teams better than W/D/L; Elo updated from pre-match odds beats goal-based Elo | A | Wunderlich & Memmert 2018 |
| Pi-ratings (separate home/away ratings from score discrepancies) were by far the most-used features of the challenge winner; recent-form features were "used only sporadically" | A | Hubáček et al. 2019 |
| Pi-ratings "outperform considerably" Elo variants and were profitable against odds over EPL 2007/08-2011/12 (betting simulation, older market) | B | Constantinou & Fenton 2013, JQAS |
| xG predicts future performance better than recent results | B | Brechot & Flepp, J. Sports Econ. 2020 |
| On EPL 2017-2022, an xG Poisson model (Gaussian likelihood on expected scores) forecasts significantly better than an observed-goals model when training samples are small and team strengths vary over time; xG is roughly unbiased for goals, but skilled teams and players can outperform it for long periods | B | Rubin 2023, Princeton senior thesis (abstract) |
| ClubElo shows a league-specific home-field advantage (e.g. 34 to 119 Elo points), a prior rating difference with an uncertainty band updated after each game, and an "at stake" column (title/relegation chances conditional on win/draw/loss) | B | clubelo.com (live page; methodology page not reachable) |
| FiveThirtyEight SPI: offensive/defensive ratings updated from a composite of adjusted goals (goals vs 10 men ≈0.8; goals while leading after 70' decay to 0.5 at 90'), shot xG and non-shot xG; actual score dropped from the update in 2018 | B | 538 methodology (archived, last edit 2020-07-02) |
| 538 quantified the gains in RPS over three seasons of the top five leagues: +xG −0.0018, +preseason Transfermarkt value −0.0011, +match importance −0.0006 (final 0.1957) | B | same |
| Transfermarkt squad values forecast international results better than FIFA ranking and Elo | B | Peeters 2018, IJF 34(1) |
| ClubElo and Transfermarkt give almost identical out-of-sample accuracy for UCL/UEL 2020/21-2024/25; combining them helps modestly | B | arXiv 2609.21674 (2026) |
| Opta Power Rankings: hierarchical Elo on results and, where available, xG, 3.3M men's games since 1990 | B | theanalyst.com power-rankings explainer |
| Promoted sides and the first 5-6 matchdays are the weakest spot; practitioners shrink to league average or prior season | C | r/algobetting 1s66qzz |

**Implication.** The current production table rates teams with a simple Elo
(results only, +65 home, no xG, no decay) and fixed 5-match rolling windows. The
strongest documented upgrades are better *rating* inputs, not more raw rolling
stats: goal-difference or xG-composite ratings, pi-ratings, odds-derived Elo,
preseason priors from squad market value, all fit on the full 2005/06+ history
that today only Phase B uses.

## 3. Players and line-ups

| Finding | Grade | Source |
|---|---|---|
| Elo team ratings and plus-minus player ratings of the starting XI perform about equally alone; using both is significantly better than either. Test: 4,225 English matches (four divisions + League Cup), 2017/18-2018/19, daily re-estimation. Informational loss in bits (log2): Elo 1.4781, plus-minus 1.4760, both 1.4721 (both vs Elo p < 0.001; vs plus-minus p < 0.05). In natural-log units the combined gain over Elo is ≈0.004. On the 4,016 matches with odds, Pinnacle pre-match 1.467 and closing 1.462 bits vs the combined model 1.479, i.e. the model still trails the close by ≈0.012 nats (p < 0.005), with proportionally normalised odds | A | Arntzen & Hvattum 2021, Statistical Modelling 21(5), accepted manuscript via nva.sikt.no (hdl 11250/3036758) |
| Player-up attack (starter npxG+xA per 90, minutes-shrunk, league-adjusted) plus team-level defence weighted to GK/CBs; "individual defensive stats are volume junk" | C | r/algobetting 1v7ye37 |
| "Lineups matter more than I expected" - largest single difference between preview and final model | C | r/algobetting 1s66qzz |
| Experienced bettors: higher leagues look unbeatable "without player level models" | C | r/algobetting 1jf33v4 |

**Implication.** Line-up information is the one domain where the literature
(Arntzen & Hvattum) and practitioners agree there is signal beyond team ratings.
It is also exactly what the market prices fastest (section 6), so its value here
is mostly in the confirmed-XI T-60 forecast and in replacing the hand-weighted
lineup scores (`xG*2 + perf*0.5`, constant fills) with a fitted player rating
(regularised plus-minus or minutes-weighted npxG+xA), shrunk by minutes.

## 4. Match context: what holds up and what is folklore

| Factor | Verdict | Grade | Source |
|---|---|---|---|
| Match importance (title/Europe/relegation stakes) | Small real gain: −0.0006 RPS at 538 | B | 538 |
| Home advantage | EPL home/away win ratio averaged 1.68 before 2020, fell to 0.94 in the empty-stadium 2020/21 season (none left), 1.26 in 2021/22, and returned to its usual level from 2022/23; lower divisions kept ~1.2 without fans; stadium moves made no clear difference | A | Jackson, Significance, 6 Oct 2025 |
| Fixture congestion (≤96h) | No effect on distance covered (meta-analysis); technical performance unchanged | B | Julian et al. 2021, Sports Medicine (PMC7846542) |
| Midweek European games | CL teams "do not seem to suffer much" domestically; away-then-away sequences hardest | B | Buchheit et al. 20-season study (Kitman Labs) |
| New-manager bounce | Regression to the mean: matched non-changes improve equally | B | van Ours & van Tuijl 2016, Economic Inquiry |
| Weather, travel, referee, H2H | No evidence found of match-result signal beyond ratings/odds | - | (absence of evidence in this pass) |

**Implication.** The current feature set already includes rest days, fixture
counts and weather. Keep them cheap and test them, but expect nothing. Match
importance is the one context feature with a measured gain and is not yet in the
model. Season 2020/21 should carry a no-crowd indicator, or home advantage should
be estimated per season, since it sits inside the training window.

## 5. Draws

- 538 inflates the diagonal of an independent double-Poisson matrix by about 9%
  (B); Dixon-Coles corrects low-score dependence (standard result; C-grade
  explainers only in this pass).
- The draw is the least probable outcome in about 30% of the challenge-winner's
  predictions and 25% of the bookmaker's; ordered (RPS-style) models that force
  monotone probabilities are a poor fit for draws (A, Hubáček et al.).
- The project's draw rate rose from 0.22 (2020/21) to 0.274 (2025/26) and 0.288
  so far in 2026/27; the production ensemble never predicts a draw by argmax and
  applies a fixed post-hoc `draw_alpha`. A score-matrix model with a fitted
  draw/low-score parameter is the principled replacement.

## 6. How the market moves

- Opening lines are posted about 10 days out with thin volume; information and
  sharp money arrive mostly on match day (A, CBS).
- Practitioners attribute pre-kickoff moves mostly to syndicates placing size
  as limits rise, and distinguish sharp moves by "who moved first" (Pinnacle and
  exchanges vs recreational books, which tend to revert) (C, r/algobetting
  1wzv3f7).
- Smaller leagues sharpen far more from open to close than the EPL; a goals-only
  Dixon-Coles lost to the close (CLV −1.6%), ratings fitted on goals implied by
  past closing odds reached break-even (C, r/algobetting 1x6dx9c).

**Implication.** For a T-24h forecast the honest comparator is the odds
available at that time (opening/pre-closing), while closing odds remain the
quality ceiling. Opening-to-closing movement is information we cannot have at
T-24h and must never enter T-24h features.

## 7. What competitors show fans

- **FotMob** match preview: injured/suspended players with status and expected
  return date; form including cup and European games; bookmaker odds;
  head-to-head; venue, surface and weather; referee cards and fouls per match vs
  league average; auto-generated insights (a key absentee's share of big
  chances, streaks, set-piece record, clean sheets); predicted line-ups days
  ahead; Opta live xG and momentum. Its terms forbid automated use, so it is a
  product reference, not a data source.
- **Opta Analyst**: win/draw/loss percentages from market odds plus Power
  Rankings; season simulations.
- **FiveThirtyEight** (closed): SPI, quality/importance match ratings, "hot"
  season simulations.

**Implication for Teamsheet.** Fans expect availability with return dates, the
referee's tendencies, form across competitions and the market price beside the
model price. The product already shows evidence beside every number; adding the
market's probability next to ours is both expected and honest.

## 8. Modelling families

| Family | Evidence | Fit for this project |
|---|---|---|
| Market-anchored (de-vigged odds as prior, small regularised residual model) | Odds dominate every comparison (A); Opta uses odds as input (B) | Highest. Phase B's market-residual logit is already at parity (1.0202 vs Bet365 1.0185) |
| Rating systems (Elo variants, pi-ratings, odds-Elo) + ordered/multinomial logit | Elo-OLR beats ordered probit, loses to odds (A via Wunderlich & Memmert's review of Hvattum & Arntzen 2010) | High; simple, robust on ~8k matches |
| Score models (Dixon-Coles, bivariate/dynamic Poisson) | Koopman & Lit 2015/2019 dynamic models (B); practitioners: DC the easy part, behind the market (C) | Medium; best for draws and as a stack input |
| GBDT on engineered features | Won the 2017 challenge (A) but dominated by odds; authors saw "little room" for new features | Current production; no better than Elo-LR here |
| Neural nets on ~1.5k-8k rows | Trees stay SOTA on medium data (A-abstract, Grinsztajn 2022); MatchOrdinalNet is worse than uniform here | Low unless foundation model (below) |

### Tabular transformers (TabPFN, TabM, FT-Transformer)

- TabPFN-3 and 3.5 (2026) report state of the art on TabArena from a single
  forward pass, beating tuned and ensembled GBDT baselines, with 3.5 targeted at
  "non-i.i.d. data with temporal or grouped splits" (B, arXiv 2605.13986,
  2609.17895). Drift-Resilient TabPFN reports better accuracy and calibration
  under temporal shift on 18 datasets (B, arXiv 2411.10634). TabM is the
  strongest *trained* tabular DL model, and its authors find MLP ensembles more
  practical than attention models (B, arXiv 2410.24210).
- Our data size (≈1,500-8,000 matches, tens of features) is TabPFN's sweet spot,
  the local RTX 4060 (8 GB) with CUDA-enabled torch 2.13 can run it, and on CPU
  v3/3.5 are capped at 5,000 training rows.
- **Licence:** TabPFN-2.5/2.6/3/3.5 weights are non-commercial and require a
  Prior Labs login and licence acceptance; TabPFN-2 weights are Apache-2.0 with
  attribution (A, PriorLabs/TabPFN README). TabM is fully open.
- No football evidence beyond Prior Labs' own demo (international matches, 87
  test matches, log loss ≈0.861, no market comparison, C).

**Verdict.** A foundation model can only squeeze more out of the same features.
This project's gap is information (ratings, line-ups, market prior), not learner
capacity: the 61-feature GBDT ensemble already ties a one-feature Elo logistic
regression. TabPFN is worth one cheap, pre-registered comparison as a drop-in
learner (expanding folds, paired bootstrap vs the existing ensemble and vs Elo-LR,
and inside the market-residual stack), and is unlikely to change the ranking
against the market by itself. Confirm the non-commercial licence is acceptable
before using v3/3.5; otherwise use v2 or TabM.

## 9. Data sources (2026 reality)

- FBref lost its Opta licence in January 2026; its archive remains but advanced
  stats no longer update (C, The Athletic / Henshaw 2026; consistent across
  sources). Do not plan features around live FBref advanced data.
- Free and usable: Understat (xG, shots, player logs; already ingested),
  football-data.co.uk (results, odds incl. Pinnacle and closing columns, referee,
  cards, corners, Asian handicap; already ingested), FPL API (availability and
  news; ingested), Transfermarkt (squad values, injury history; not ingested,
  scraping terms to check), StatsBomb open data (limited competitions).
- Already on disk but unused by the match model: Pinnacle and closing odds,
  Asian handicap and over/under lines, referee, half-time scores, cards, Understat
  xGChain/xGBuildup, FPL ICT/form fields, kickoff time. Asian handicap coverage in
  `combined_football_data.csv` (checked 27 Oct): line `AHh`/`AHCh` and Bet365,
  market-average and maximum prices 100% (opening and closing), Pinnacle 89%.

## 10. Testable hypotheses for this project, in priority order

Each would be a pre-registered Phase B experiment: expanding folds on 2005/06+
(xG from 2014/15), metric = paired log loss/RPS vs de-vigged Bet365 pre-closing
and Pinnacle/market closing, frozen before the 2025/26 retrospective. None of
these touches the pinned live-evaluation files.

1. **Shin/log de-vigging** for every odds-derived benchmark and feature, plus an
   **Asian-handicap-derived probability** (Hegarty & Whelan mapping) compared
   against de-vigged 1X2 as the market prior.
2. **Market-anchored stack:** logit on de-vigged pre-closing log-odds + model
   log-odds; the fitted weights show how much each model adds.
3. **Better ratings on the full history:** goal-difference Elo, pi-ratings,
   odds-derived Elo (Wunderlich & Memmert), xG-composite attack/defence (538
   style), each as a single-covariate ordered/multinomial logit first.
4. **Preseason priors** from prior-season rating plus squad market value, with
   heavier shrinkage for promoted clubs and early matchdays.
5. **Fitted player ratings** for the expected/confirmed XI replacing the
   hand-weighted lineup scores; test team + player covariates together
   (Arntzen & Hvattum).
6. **Draw model:** Dixon-Coles or diagonal-inflated Poisson score matrix,
   replacing post-hoc `draw_alpha`.
7. **Match importance** (title/Europe/relegation stakes from simulated tables)
   and a 2020/21 no-crowd home-advantage term.
8. **Learner swap:** TabPFN / TabM vs the current GBDT ensemble on identical
   features (section 8).
9. **Low-expectation context checks:** rest, congestion, European midweek,
   referee, weather; keep only what survives the paired test.

## 11. Open questions

- Whether Transfermarkt data can be used under its terms for this project
  (user approved adding squad values, 27 Oct). Terms checked 27 Oct
  (transfermarkt.co.uk/intern/anb, section 11.1): automated access by bots,
  spiders or screen scraping is not permitted, and using the content "for the
  training or development of artificial intelligence (AI), including ...
  machine learning, neural networks or other AI systems" is prohibited; text
  and data mining is reserved under Section 44b UrhG. robots.txt allows general
  agents. dcaribou/transfermarkt-datasets is CC0, but that is its maintainer's
  waiver over data derived from Transfermarkt, and it is frozen: valuations end
  2026-06-12, no 2026/27 squads, updates paused indefinitely (its discussion
  #383). Not ingested; decision with the user.
- User decision 27 Oct: try TabPFN (v3.5 and v2), TabM and the current ensemble
  and keep whichever wins on accuracy and feasibility.

## Sources opened in this pass

- Wunderlich & Memmert 2018: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0198668
- Hubáček, Šourek & Železný 2019: https://link.springer.com/article/10.1007/s10994-018-5704-6
- Constantinou & Fenton 2013: https://doi.org/10.1515/jqas-2012-0036
- Arntzen & Hvattum 2021 (accepted manuscript): https://hdl.handle.net/11250/3036758
- Brechot & Flepp: https://ideas.repec.org/p/zrh/wpaper/374.html
- Peeters 2018: https://ideas.repec.org/a/eee/intfor/v34y2018i1p17-29.html
- van Ours & van Tuijl: https://ideas.repec.org/p/tiu/tiutis/3e3b1dc7-5aae-495e-bf77-cfe6793d066d.html
- Elo vs Transfermarkt, UEFA 2020/21-2024/25: https://arxiv.org/abs/2609.21674
- Julian et al. 2021: https://pmc.ncbi.nlm.nih.gov/articles/PMC7846542/
- Buchheit et al. (congestion): https://www.kitmanlabs.com/blog/verheijen-20-year-study/
- Buchdahl, Wisdom of the Crowd: https://www.football-data.co.uk/The_Wisdom_of_the_Crowd_updated.pdf
- Albertsen (CBS): https://research-api.cbs.dk/ws/portalfiles/portal/60750333/237159_final_digital.pdf
- FiveThirtyEight SPI methodology (archived): https://web.archive.org/web/2023/https://fivethirtyeight.com/methodology/how-our-club-soccer-predictions-work/
- Opta predictions: https://theanalyst.com/articles/opta-football-predictions
- Opta Power Rankings: https://theanalyst.com/articles/power-rankings-your-club-ranked
- FotMob preview (Liverpool v Arsenal, 1 Nov 2026): https://www.fotmob.com/matches/liverpool-vs-arsenal/2tmaz7
- Koopman & Lit 2019: https://doi.org/10.1016/J.IJFORECAST.2018.10.011
- Grinsztajn et al. 2022: https://arxiv.org/abs/2207.08815
- TabM: https://arxiv.org/abs/2410.24210
- TabPFN-3: https://arxiv.org/abs/2605.13986 ; TabPFN-3.5: https://arxiv.org/abs/2609.17895
- Drift-Resilient TabPFN: https://arxiv.org/abs/2411.10634
- TabPFN licence and limits: https://github.com/PriorLabs/TabPFN
- Prior Labs football demo: https://github.com/PriorLabs/tabpfn-football-predictions
- Data sources 2026: https://www.liamhenshaw.com/writing/where-to-find-football-data
- Hegarty & Whelan 2023: https://www.ucd.ie/economics/t4media/WP23_05.pdf
- Rubin 2023 (Princeton thesis abstract): https://dataspace.princeton.edu/handle/88435/dsp01xw42nc19k
- Jackson 2025, Significance: https://significancemagazine.com/home-advantage-whats-changed-since-covid/
- ClubElo: https://clubelo.com/
- Reddit threads (r/algobetting): 1v7ye37, 1x6dx9c, 1s66qzz, 1rr58y9, 1jf33v4,
  1wzv3f7, 1ozd0dm, 1plaglc, 10dqn0y; r/SoccerBetting 1wi14yc
