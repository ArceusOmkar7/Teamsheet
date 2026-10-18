# #0014 Understat fetcher records anomalous player rows as completed and merge_into_raw never validates them; invalid match batches can poison live features.

- 2026-10-18T08:54:49Z `issue`: Understat fetcher records anomalous player rows as completed and merge_into_raw never validates them; invalid match batches can poison live features. [src/data_collection/understat_player_fetcher.py]
- 2026-10-18T09:02:14Z `attempt`: Validate player identity/minutes/team counts and duplicate rows before staging and merging; invalid-batch persistence and merge regression tests both pass. [src/data_collection/understat_player_fetcher.py] (worked)
- 2026-10-18T09:35:36Z `fix`: Anomalous/duplicate/null player batches cannot be staged or merged; 65 real 2026/27 match batches passed validation and 2,007 sourced rows were merged. [src/data_collection/understat_player_fetcher.py]
