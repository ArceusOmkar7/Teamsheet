import os

# Keep the suite hermetic: the API lifespan otherwise runs live ingestion and
# writes snapshots into data/live_evaluation (#0035).
os.environ["TEAMSHEET_SKIP_STARTUP_INGESTION"] = "1"

import pytest

from src.utils.config import DATA_DIR, PROCESSED_DIR

# data/ is not in git, so CI has none. There, a test that stops on a missing data/ file is skipped;
# with a built data/ every failure still counts.
DATA_BUILT = (PROCESSED_DIR / "match_features.csv").exists()


def _skip_without_data():
    try:
        return (yield)
    except FileNotFoundError as exc:
        if DATA_BUILT or not str(exc.filename).startswith(str(DATA_DIR)):
            raise
        pytest.skip(f"data/ not built: {exc.filename}")


@pytest.hookimpl(wrapper=True)
def pytest_runtest_setup(item):
    return (yield from _skip_without_data())


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item):
    return (yield from _skip_without_data())
