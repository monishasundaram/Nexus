import os
from pathlib import Path

from .envfile import load_env_file

BASE_DIR = Path(__file__).resolve().parent.parent
load_env_file(BASE_DIR / ".env")  # optional settings file (see .env.example); real environment variables win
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

# Security and reliability (Phase 9). All of these can be changed with environment variables.
def _csv(name: str, default: str) -> list[str]:
    return [x.strip() for x in os.getenv(name, default).split(",") if x.strip()]


# NEXUS has no login. It is meant for a local or controlled network, so only these Host names are served.
ALLOWED_HOSTS = _csv("NEXUS_ALLOWED_HOSTS", "localhost,127.0.0.1")
CORS_ORIGINS = _csv("NEXUS_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
MAX_BODY_BYTES = int(os.getenv("NEXUS_MAX_BODY_BYTES", "2000000"))          # largest accepted request body
HEAVY_LIMIT_PER_MINUTE = int(os.getenv("NEXUS_HEAVY_LIMIT_PER_MINUTE", "60"))  # simulations, analyses, reports, explanations
