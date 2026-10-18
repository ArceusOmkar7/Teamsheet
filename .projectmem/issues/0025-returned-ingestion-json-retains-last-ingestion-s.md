# #0025 Returned ingestion JSON retains last_ingestion status running even after the run completes; persisted status and console summary have the correct final state.

- 2026-10-18T15:41:42Z `issue`: Returned ingestion JSON retains last_ingestion status running even after the run completes; persisted status and console summary have the correct final state. [src/data_collection/update_pipeline.py]
- 2026-10-18T15:43:35Z `attempt`: Regression reproduced missing final run metadata in returned JSON. Finalizer now attaches the completed persisted run state to the returned coverage object. [src/data_collection/update_pipeline.py] (worked)
- 2026-10-18T15:44:22Z `fix`: Returned ingestion coverage now carries the exact completed run timestamp/status written to disk. The 19 ingestion regressions pass, including final returned-state and post-capture eight-result checks. [src/data_collection/update_pipeline.py]
