# #0010 Phase B historical backfill stops at 2010/11: exact alias table omits Blackpool; fail-closed validation caught unmapped club.

- 2026-10-18T08:27:09Z `issue`: Phase B historical backfill stops at 2010/11: exact alias table omits Blackpool; fail-closed validation caught unmapped club. [src/data_collection/historical_backfill.py]
- 2026-10-18T08:29:32Z `attempt`: Added exact Blackpool alias; verified 2005/06-2016/17, then strict validation found Huddersfield missing too. [src/data_collection/historical_backfill.py] (partial)
- 2026-10-18T08:31:19Z `attempt`: Added Huddersfield; all 21 results seasons and six historical Understat schedules downloaded; join rejects Understat name 'Queens Park Rangers' until an exact alias is added. [src/data_collection/historical_backfill.py] (partial)
- 2026-10-18T08:31:41Z `attempt`: Added exact Queens Park Rangers alias; club matching now passes, but cross-source join correctly rejects historical date disagreements; investigate timestamps before accepting xG. [src/data_collection/historical_backfill.py] (partial)
- 2026-10-18T08:33:15Z `attempt`: Exact Blackpool/Huddersfield/Queens Park Rangers aliases now pass all 21 result seasons and six historical Understat schedules; backfill writes 7,980 real matches. [src/data_collection/historical_backfill.py] (worked)
- 2026-10-18T08:33:17Z `fix`: Historical aliases resolved explicitly; complete 2005/06-2025/26 backfill validates and writes 7,980 matches without fuzzy team matching. [src/data_collection/historical_backfill.py]
