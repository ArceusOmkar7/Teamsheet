# #0047 Production FixturePredictor imports and loads PyTorch models, but pyproject.toml does not declare torch, so a clean deployment cannot start reliably.

- 2026-11-02T17:02:29Z `issue`: Production FixturePredictor imports and loads PyTorch models, but pyproject.toml does not declare torch, so a clean deployment cannot start reliably. [pyproject.toml]
- 2026-11-02T17:04:25Z `attempt`: Declared torch as a direct runtime dependency and documented CPU-only PyTorch installation for the GCP VM; lockfile and clean-start verification still pending. [pyproject.toml] (partial)
- 2026-11-02T17:04:47Z `attempt`: Tried to refresh uv.lock offline, but sandboxed uv could not write its interpreter cache under AppData and exited before resolving. [uv.lock] (failed)
- 2026-11-02T17:05:03Z `attempt`: Retried uv.lock refresh outside the sandbox in offline mode; resolution still failed because the research-group pytorch-tabnet package was not cached. [uv.lock] (failed)
- 2026-11-02T17:06:21Z `attempt`: Application import and direct torch declaration check passed, but sandboxed `uv lock --check` could not access uv's AppData interpreter cache; rerunning that check outside the sandbox. [uv.lock] (partial)
- 2026-11-02T17:11:33Z `attempt`: Added torch>=2.13.0 as a direct dependency, regenerated uv.lock with only the expected two lock entries, and verified the current application imports successfully. [pyproject.toml] (worked)
- 2026-11-02T17:11:39Z `fix`: Clean installs now declare PyTorch explicitly; GCP instructions install the CPU-only wheel before project dependencies to avoid CUDA runtime bloat. [pyproject.toml]
