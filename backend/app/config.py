import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'nexus.db').as_posix()}")
MODEL_VERSION = "1.0.0"

# Size limits protect the API and the future simulation engine
MAX_NODES = 500
MAX_EDGES = 2000
MAX_EVENTS = 50        # events per scenario
MAX_TIME = 10_000.0    # largest allowed start time or duration (hours)
MAX_MODIFICATIONS = 30  # intervention modifications per scenario

# Sensitivity / uncertainty analysis limits
MAX_SWEEP_RUNS = 100     # engine runs per sweep, including the baseline run
MAX_MC_RUNS = 500        # Monte Carlo runs
MAX_ANALYSIS_SECONDS = 20.0  # wall-clock budget of one analysis

# Reports (Phase 8)
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", str(BASE_DIR / "storage" / "reports")))
MAX_QUESTION_CHARS = 500

# Optional AI explanations. The key is read from the environment on the SERVER only; it is never sent to the browser.
# Without a key the deterministic explainer is used and everything else works.
AI_DEFAULT_MODEL = "claude-sonnet-5-5"
AI_TIMEOUT_SECONDS = 30.0
AI_MAX_ANSWER_CHARS = 1500
