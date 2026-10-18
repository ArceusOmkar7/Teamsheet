# #0018 Legacy upcoming-fixture pipeline replays latest finished matches or invents a static slate when no scheduled fixtures exist; violates sourced-fixture requirement.

- 2026-10-18T09:26:14Z `issue`: Legacy upcoming-fixture pipeline replays latest finished matches or invents a static slate when no scheduled fixtures exist; violates sourced-fixture requirement. [src/pipeline/fixture_pipeline.py]
- 2026-10-18T09:41:44Z `attempt`: Removed static/historical upcoming-slate fallbacks; no-source regression now passes, cached hypothetical slates are filtered, and fixture-pipeline tests use temporary stores. [src/pipeline/fixture_pipeline.py] (worked)
- 2026-10-18T09:41:47Z `fix`: Legacy upcoming endpoints only expose source-verified scheduled fixtures; no schedule means an empty result, with prior cached artifacts preserved but not misrepresented. [src/pipeline/fixture_pipeline.py]
