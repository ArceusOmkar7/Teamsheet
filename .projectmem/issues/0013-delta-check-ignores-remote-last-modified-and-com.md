# #0013 Delta check ignores remote Last-Modified and compares processed matches with stale local CSV; active-season updates and missing Understat player logs can stay permanently UP_TO_DATE.

- 2026-10-18T08:52:57Z `issue`: Delta check ignores remote Last-Modified and compares processed matches with stale local CSV; active-season updates and missing Understat player logs can stay permanently UP_TO_DATE. [src/data_collection/update_pipeline.py]
- 2026-10-18T09:02:11Z `attempt`: Added content-hash-bound HTTP validators and remote-unverified state; stale local CSV regression now passes (previously returned UP_TO_DATE). [src/data_collection/update_pipeline.py] (worked)
- 2026-10-18T09:35:33Z `fix`: HTTP validators are now tied to CSV content hashes; real refresh detected the changed 2026/27 feed, updated 60 results, and keeps missing coverage/network failures explicit. Changed-validator, tampered-cache and failed-network tests pass. [src/data_collection/update_pipeline.py]
