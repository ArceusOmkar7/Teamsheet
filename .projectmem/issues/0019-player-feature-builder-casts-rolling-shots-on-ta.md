# #0019 Player feature builder casts rolling shots_on_target sums to int, crashing when unavailable observed SOT correctly remains NaN; must preserve missingness instead of inventing zeros.

- 2026-10-18T09:27:16Z `issue`: Player feature builder casts rolling shots_on_target sums to int, crashing when unavailable observed SOT correctly remains NaN; must preserve missingness instead of inventing zeros. [src/features/player_features.py]
- 2026-10-18T09:35:49Z `attempt`: Rolling SOT/card sums now preserve NaN as floats; real-player-window regression and full 68,671-row feature rebuild pass without inventing zeros. [src/features/player_features.py] (worked)
- 2026-10-18T09:35:52Z `fix`: Missing observed rolling counts no longer crash integer conversion. Full feature rebuild completed; unavailable player-model inputs remain guarded. [src/features/player_features.py]
