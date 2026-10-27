import os

# Keep the suite hermetic: the API lifespan otherwise runs live ingestion and
# writes snapshots into data/live_evaluation (#0035).
os.environ["TEAMSHEET_SKIP_STARTUP_INGESTION"] = "1"
