"""
run.py
======
One command for the whole app: refresh every data source, rebuild features and fixture cards, then serve
the FastAPI backend (port 8000) and the Vite frontend (port 5173) until Ctrl+C.

Steps (each a subprocess with the project's .venv Python, logged to data/logs/run_<time>.log):
  1. update_pipeline        results, odds, weather, FPL, Understat, crosswalk, features, live evaluation
  2. historical_backfill    2005/06+ results/odds/xG the production score model reads
  3. StatsBomb 360 demo     only when data/processed/freeze_frames_sample.json is missing
  4. transfermarkt_fetcher  squad values for the explorer (cached; first run ~17 min)
  5. fotmob_fetcher         matches, teams, players and coaches 2010/11+ (cached; first run ~30 min)
  6. fotmob_tables          FotMob tables and crosswalks
  7. fotmob --snapshot      pre-kickoff injury/suspension snapshots of the next 10 days
  8. fixture_pipeline       upcoming fixture cards

Design decisions:
  - A failed step is reported and the rest still run, so the app serves the last good data; the summary
    lists every failure and the exit code is non-zero if any step failed. update_pipeline's exit code 2
    means source gaps (e.g. results not yet published), not a crash, so it counts as a warning.
  - The API's own startup ingestion is disabled (TEAMSHEET_SKIP_STARTUP_INGESTION=1) because step 1 just
    ran it.
  - Readiness is polled on the real endpoints (/api/health, the Vite page) with deadlines; no fixed sleeps.
  - Ctrl+C, or either server exiting, stops both (process-tree kill on Windows: npm starts node children).

Run: python run.py                  ingest everything, then serve
     python run.py --skip-ingest    serve the existing data
     python run.py --ingest-only    refresh data, do not serve
     python run.py --no-browser     do not open the browser
"""

import argparse
import datetime
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
VENV_PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PY = str(VENV_PY) if VENV_PY.exists() else sys.executable
API_URL = "http://127.0.0.1:8000/api/health"
WEB_URL = "http://127.0.0.1:5173/"
API_READY_SECONDS = 300  # model artifacts load at startup
WEB_READY_SECONDS = 120
POLL_SECONDS = 1.0  # readiness poll interval

INGEST_STEPS = [
    # (name, args, exit codes that count as success, exit codes that count as a warning)
    ("Results, odds, weather, FPL, Understat, features",
     ["-m", "src.data_collection.update_pipeline"], {0}, {2}),
    ("Historical results and odds 2005/06+", ["-m", "src.data_collection.historical_backfill"], {0}, set()),
    ("StatsBomb 360 demo frames", ["scripts/extract_real_statsbomb_360.py"], {0}, set()),
    ("Transfermarkt squads and values", ["-m", "src.data_collection.transfermarkt_fetcher"], {0}, set()),
    ("FotMob matches, teams, players, coaches",
     ["-m", "src.data_collection.fotmob_fetcher", "2010", "2026", "--players"], {0}, set()),
    ("FotMob tables and crosswalks", ["-m", "src.data_collection.fotmob_tables"], {0}, set()),
    ("FotMob injury/suspension snapshot (next 10 days)", ["-m", "src.data_collection.fotmob_fetcher", "--snapshot", "10"],
     {0}, set()),
    ("Upcoming fixture predictions (24h)", ["-m", "src.pipeline.fixture_pipeline"], {0}, set()),
    ("Upcoming fixture predictions (1h)", ["-m", "src.pipeline.fixture_pipeline", "--horizon", "confirmed_lineup"], {0}, set()),
]


class Log:
    """Writes to the console and to the run log."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.fh = path.open("a", encoding="utf-8")

    def __call__(self, line: str = "") -> None:
        print(line, flush=True)
        self.fh.write(line + "\n")
        self.fh.flush()


def run_step(log: Log, name: str, args, ok: set, warn: set) -> str:
    log(f"\n=== {name} ===")
    start = time.time()
    proc = subprocess.Popen([PY, *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env={**os.environ, "PYTHONIOENCODING": "utf-8"}, text=True, encoding="utf-8",
                            errors="replace")
    for line in proc.stdout:
        log(line.rstrip())
    code = proc.wait()
    status = "ok" if code in ok else "warning" if code in warn else "FAILED"
    log(f"--- {name}: {status} (exit {code}, {time.time() - start:.0f}s)")
    return status


def ingest(log: Log) -> list:
    results = []
    for name, args, ok, warn in INGEST_STEPS:
        if args[0] == "scripts/extract_real_statsbomb_360.py" and (
                ROOT / "data/processed/freeze_frames_sample.json").exists():
            results.append((name, "skipped (present)"))
            continue
        results.append((name, run_step(log, name, args, ok, warn)))
    log("\n=== Ingestion summary ===")
    for name, status in results:
        log(f"  {status:<18} {name}")
    return results


def port_in_use(url: str) -> bool:
    try:
        urllib.request.urlopen(url, timeout=2)
        return True
    except urllib.error.HTTPError:
        return True
    except (urllib.error.URLError, OSError):
        return False


def wait_until_ready(url: str, proc: subprocess.Popen, deadline_seconds: float, name: str) -> None:
    deadline = time.time() + deadline_seconds
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"{name} exited with code {proc.returncode} before it was ready")
        try:
            with urllib.request.urlopen(url, timeout=5) as res:
                if res.status == 200:
                    return
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(POLL_SECONDS)  # readiness poll interval
    raise RuntimeError(f"{name} not ready at {url} after {deadline_seconds:.0f}s")


def stop(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        os.killpg(proc.pid, signal.SIGTERM)
    proc.wait(timeout=30)


def serve(log: Log, open_browser: bool) -> int:
    npm = shutil.which("npm")
    if npm is None:
        log("npm not found on PATH: install Node.js to run the frontend")
        return 1
    for url, name in ((API_URL, "backend port 8000"), (WEB_URL, "frontend port 5173")):
        if port_in_use(url):
            log(f"{name} is already in use; stop the other server first")
            return 1
    if not (FRONTEND / "node_modules").exists():
        log("\n=== Installing frontend dependencies (npm install) ===")
        subprocess.run([npm, "install"], cwd=FRONTEND, check=True)

    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    backend = subprocess.Popen([PY, "-m", "uvicorn", "src.api.main:app", "--host", "127.0.0.1", "--port", "8000"],
                               cwd=ROOT, env={**os.environ, "TEAMSHEET_SKIP_STARTUP_INGESTION": "1"}, **group)
    # Vite's default 'localhost' can bind IPv6 ::1 only on Windows; pin IPv4 to match WEB_URL.
    frontend = subprocess.Popen([npm, "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173", "--strictPort"],
                                cwd=FRONTEND, **group)
    try:
        log("\nWaiting for the backend (loads model artifacts) ...")
        wait_until_ready(API_URL, backend, API_READY_SECONDS, "backend")
        wait_until_ready(WEB_URL, frontend, WEB_READY_SECONDS, "frontend")
        log(f"\nReady: app {WEB_URL}   API {API_URL.rsplit('/api', 1)[0]}/docs   (Ctrl+C to stop)")
        if open_browser:
            import webbrowser
            webbrowser.open(WEB_URL)
        while backend.poll() is None and frontend.poll() is None:
            time.sleep(POLL_SECONDS)  # supervise: stop both when either exits
        log(f"\nA server exited (backend {backend.poll()}, frontend {frontend.poll()}); stopping the other")
        return 1
    except KeyboardInterrupt:
        log("\nStopping ...")
        return 0
    except RuntimeError as exc:
        log(f"\n{exc}")
        return 1
    finally:
        stop(frontend)
        stop(backend)


def main() -> int:
    parser = argparse.ArgumentParser(description="Refresh all data, then serve the backend and frontend.")
    parser.add_argument("--skip-ingest", action="store_true", help="serve the existing data")
    parser.add_argument("--ingest-only", action="store_true", help="refresh data, do not serve")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args()
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log = Log(ROOT / "data" / "logs" / f"run_{stamp}.log")
    log(f"football_pred run {stamp}  (python: {PY}; log: {log.path})")

    failed = []
    if not args.skip_ingest:
        failed = [name for name, status in ingest(log) if status == "FAILED"]
    code = 0 if args.ingest_only else serve(log, not args.no_browser)
    if failed:
        log(f"\n{len(failed)} ingestion step(s) failed: {', '.join(failed)}. See {log.path}")
    return code or (1 if failed else 0)


if __name__ == "__main__":
    sys.exit(main())
