# #0022 Player projection prototype refits after scoring, so deployment weights would differ from retrospectively evaluated weights.

- 2026-10-18T12:39:14Z `issue`: Player projection prototype refits after scoring, so deployment weights would differ from retrospectively evaluated weights. [src/models/player_projection.py]
- 2026-10-18T12:48:16Z `attempt`: Removed post-evaluation refit; persisted weights reproduce every reported retrospective score to 1e-12 in real-data regression tests. [src/models/player_projection.py] (worked)
- 2026-10-18T12:48:18Z `fix`: Deployment uses the exact evaluated weights fitted through 2024-05-19; regression independently recomputes all three 2025/26 metrics from saved artifact. [src/models/player_projection.py]
