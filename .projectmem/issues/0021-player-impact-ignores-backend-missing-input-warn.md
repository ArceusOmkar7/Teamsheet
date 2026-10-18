# #0021 Player impact ignores backend missing-input warning and renders a large empty pitch when projections are withheld.

- 2026-10-18T12:30:41Z `issue`: Player impact ignores backend missing-input warning and renders a large empty pitch when projections are withheld. [frontend/src/components/PredictionCard.tsx]
- 2026-10-18T12:32:51Z `attempt`: Typed and rendered backend projection warning; hide pitch/tables when both player lists are empty. Real ARS-CHE API + React render now shows warning and no empty pitch. [frontend/src/components/PredictionCard.tsx] (worked)
- 2026-10-18T12:33:17Z `fix`: Player impact now shows the API missing-input warning and hides the empty pitch/tables. Verified with actual ARS-CHE response and React rendering; TypeScript, Vite build and design detector pass. Restoring player predictions remains model/data work. [frontend/src/components/PredictionCard.tsx]
