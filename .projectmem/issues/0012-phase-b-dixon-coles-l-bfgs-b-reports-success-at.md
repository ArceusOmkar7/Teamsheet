# #0012 Phase B Dixon-Coles L-BFGS-B reports success at initialization after infeasible rho steps; 2022-08-05 xi=.001 has max gradient 198.5 despite convergence.

- 2026-10-18T08:39:41Z `issue`: Phase B Dixon-Coles L-BFGS-B reports success at initialization after infeasible rho steps; 2022-08-05 xi=.001 has max gradient 198.5 despite convergence. [src/models/phase_b_models.py]
- 2026-10-18T08:40:44Z `attempt`: Replaced inf/zero-gradient infeasible DC steps with a differentiable finite barrier and added projected-gradient convergence guard; real 2022-08-05 regression and all 15 Phase B tests pass. [src/models/phase_b_models.py] (worked)
- 2026-10-18T08:40:47Z `fix`: DC false convergence reproduced at max gradient 198.5, fixed with finite line-search barrier and independent convergence check; regression test passes. Pre-fix selections invalidated by code hashes and must be rerun. [src/models/phase_b_models.py]
