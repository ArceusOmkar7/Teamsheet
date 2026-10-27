# #0034 b2 harness validated forecaster names but not extra_comparisons; b2-02 development run failed at the end with KeyError 'elo_lr' (no results written)

- 2026-10-27T17:16:57Z `issue`: b2 harness validated forecaster names but not extra_comparisons; b2-02 development run failed at the end with KeyError 'elo_lr' (no results written) [experiments/b2_harness.py]
- 2026-10-27T17:19:04Z `fix`: load_spec now rejects extra_comparisons naming unscored forecasters (test added, 9 harness tests pass); b2-02 spec amended to score elo_lr before any results existed; rerun completed [experiments/b2_harness.py]
