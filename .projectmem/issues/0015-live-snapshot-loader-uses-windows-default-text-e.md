# #0015 Live snapshot loader uses Windows default text encoding for UTF-8 FPL JSON; accented player names trigger UnicodeDecodeError before any forecast.

- 2026-10-18T09:12:51Z `issue`: Live snapshot loader uses Windows default text encoding for UTF-8 FPL JSON; accented player names trigger UnicodeDecodeError before any forecast. [src/data_collection/live_sources.py]
- 2026-10-18T09:32:56Z `attempt`: FPL snapshots are decoded explicitly as UTF-8; the archived real 380-fixture/667-player snapshot now loads and cross-source verification passes. [src/data_collection/live_sources.py] (worked)
- 2026-10-18T09:32:58Z `fix`: Explicit UTF-8 JSON decoding fixes the Windows accented-name failure; verified against the real archived FPL snapshot. [src/data_collection/live_sources.py]
