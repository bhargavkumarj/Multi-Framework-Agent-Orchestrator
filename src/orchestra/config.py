"""Models, paths and timeouts.

``WORKER_MODEL`` reaches the workers through the environment, because the
TypeScript one cannot import this file.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(override=True)

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent.parent

# the built games and the shared board file
SITE_DIR = Path(os.environ.get("SITE_DIR", PROJECT_ROOT / "site")).resolve()
BOARD_PATH = SITE_DIR / "board.sqlite"

ORCHESTRATOR_MODEL = os.environ.get("ORCHESTRATOR_MODEL", "gemini-3.5-flash")  # cheaper: gemini-3.1-flash-lite
WORKER_MODEL = os.environ.get("WORKER_MODEL", "gpt-5.5")  # cheaper: gpt-5.4-mini

# a normal run takes about 15 calls
MAX_ORCHESTRATOR_CALLS = int(os.environ.get("MAX_ORCHESTRATOR_CALLS", "80"))
# per game; a quick check takes about five
MAX_QA_CALLS = int(os.environ.get("MAX_QA_CALLS", "25"))

# after this the worker and its child processes are killed
WORKER_TIMEOUT_S = int(os.environ.get("WORKER_TIMEOUT_S", "300"))
QA_TIMEOUT_S = int(os.environ.get("QA_TIMEOUT_S", "150"))
CLOSE_TIMEOUT_S = int(os.environ.get("CLOSE_TIMEOUT_S", "10"))

# run the QA browser without a window
QA_HEADLESS = os.environ.get("QA_HEADLESS") == "1"

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")
