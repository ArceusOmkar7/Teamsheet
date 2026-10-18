# #0023 Startup prints UP_TO_DATE despite five unconfirmed source results; ingestion timestamps and source discrepancy are not visible in the frontend.

- 2026-10-18T12:41:18Z `issue`: Startup prints UP_TO_DATE despite five unconfirmed source results; ingestion timestamps and source discrepancy are not visible in the frontend. [src/data_collection/update_pipeline.py]
- 2026-10-18T12:48:20Z `attempt`: Added SOURCE_GAP cache status, persisted real run timestamps/failures, distinct freshness UI with refresh, and source reconciliation audit. Live UI shows today’s check, 2026-10-12 results and incomplete 60-match coverage. [src/data_collection/update_pipeline.py] (worked)
- 2026-10-18T12:53:17Z `fix`: Verified-cache source gaps are explicit, ingestion run timestamps/failures persist separately from result dates, and the live dashboard shows incomplete coverage. 17 ingestion regressions pass; five unconfirmed provider results remain safely excluded. [src/data_collection/update_pipeline.py]
