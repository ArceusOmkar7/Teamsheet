# #0044 Adding portraits widens the prediction squad table beyond 390px mobile viewport (document scrollWidth407); manager rows fit but table needs its own horizontal scroll container.

- 2026-11-01T15:57:37Z `issue`: Adding portraits widens the prediction squad table beyond 390px mobile viewport (document scrollWidth407); manager rows fit but table needs its own horizontal scroll container. [frontend/src/components/PredictionCard.tsx]
- 2026-11-01T15:58:32Z `attempt`: Wrapped each portrait-bearing squad table in a horizontal overflow container and set min-w-0 on its grid child; browser confirms document width380 at390px with managers/portraits intact. [frontend/src/components/PredictionCard.tsx] (worked)
- 2026-11-01T15:58:35Z `fix`: Prediction tables with player portraits now scroll within their container; mobile page fits390px (scrollWidth380). Manager rows remain stacked and readable. [frontend/src/components/PredictionCard.tsx]
