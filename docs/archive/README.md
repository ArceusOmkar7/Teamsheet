# Archive

Reports and guides kept for the record. None of them describes the current system. The
2026-10-11 audit found their numbers came from leaky features and mislabelled odds, and the
legacy neural ensemble they describe is now only a benchmark comparison. For current results
see [`../benchmark_2025_2026.md`](../benchmark_2025_2026.md) and
[`../phase_b2_findings.md`](../phase_b2_findings.md); for status see [`../HANDOFF.md`](../HANDOFF.md).

| File | What it was |
|---|---|
| `benchmark_results.md` | Pre-audit benchmark guide (2024/25 holdout) |
| `retrained_2026_benchmark_results.md` / `.html` | Pre-audit 2025/26 retrain report (leaky lineups, holdout-fitted temperature) |
| `phase5a_report.html` … `phase5d_report.html` | Phase 5 training-change, feature, architecture and ensembling reports |
| `phase6_ablation_report.md`, `phase6_ablation_results.json` | Phase 6 "spatial-tactical" ablation; its features were hand-entered priors or proxies (issue #0008) |
| `deep_learning_architecture_guide.md`, `nn_diagrams.md` | Guide and diagrams for the MatchMLP / ensemble stack that production no longer uses |
| `reasoning.md` | Long-form design notes from the pre-audit phases |

`experiments/run_phase6_ablation.py` writes its outputs here if it is ever rerun.
