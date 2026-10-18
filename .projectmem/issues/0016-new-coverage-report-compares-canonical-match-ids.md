# #0016 New coverage report compares canonical match IDs with player_match_stats M_<Understat game_id> IDs, falsely reporting all 60 live matches missing player data.

- 2026-10-18T09:14:32Z `issue`: New coverage report compares canonical match IDs with player_match_stats M_<Understat game_id> IDs, falsely reporting all 60 live matches missing player data. [src/data_collection/data_quality.py]
- 2026-10-18T09:32:51Z `attempt`: Coverage now maps M_<game_id> through the sourced Understat schedule to canonical fixture IDs; regression passes and real report finds 0 missing player matches among the 60 processed live matches. [src/data_collection/data_quality.py] (worked)
- 2026-10-18T09:32:53Z `fix`: Corrected mixed match-ID domains in coverage report; real 2026/27 coverage is 60/60 player batches, with the separate five-result provider lag retained. [src/data_collection/data_quality.py]
