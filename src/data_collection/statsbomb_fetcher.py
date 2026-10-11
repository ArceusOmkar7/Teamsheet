"""
src/data_collection/statsbomb_fetcher.py
=========================================
Loader for StatsBomb 360 open-data shot freeze frames served by the data explorer.

Inputs:  data/processed/freeze_frames_sample.json, written by scripts/extract_real_statsbomb_360.py
         (StatsBomb open data: Euro 2024 Final Spain v England and Serbia v England).
Outputs: list of freeze-frame event dicts for /api/data/freeze-frames.

Design decisions:
  - Demo content only: not Premier League and not a model input.
  - Missing file -> empty list and a warning; no hand-written fallback events (removed 2026-10-11, #0008).

Run: python scripts/extract_real_statsbomb_360.py   (to (re)generate the JSON)
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from src.utils.config import PROCESSED_DIR

logger = logging.getLogger(__name__)
FREEZE_FRAMES_JSON = PROCESSED_DIR / "freeze_frames_sample.json"


def load_freeze_frames(input_file: Path = FREEZE_FRAMES_JSON) -> List[Dict[str, Any]]:
    """Returns the extracted freeze-frame events, or [] if the file has not been generated."""
    if not input_file.exists():
        logger.warning("%s missing; run scripts/extract_real_statsbomb_360.py", input_file)
        return []
    with open(input_file, "r", encoding="utf-8") as f:
        return json.load(f)
