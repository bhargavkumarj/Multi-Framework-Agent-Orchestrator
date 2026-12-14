"""The list of workers and how to launch them.

A worker is on the team if its file is there. The Mastra one also needs its npm
dependencies installed.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from orchestra.config import PROJECT_ROOT

PYTHON_WORKERS = PROJECT_ROOT / "src" / "orchestra" / "workers"
TS_WORKERS = PROJECT_ROOT / "workers_ts"

#: One record per framework, in the order they are taught.
#:   key     also the slug — the folder its game is built into
#:   module  Python workers are launched as modules, so the package imports cleanly
#:   path    TypeScript workers are launched by file path through npx tsx
#:   colour  a rich colour, so the live board reads at a glance
WORKERS: list[dict] = [
    {
        "key": "strands",
        "name": "AWS Strands",
        "colour": "cyan",
        "runner": "python",
        "module": "orchestra.workers.strands_worker",
        "file": PYTHON_WORKERS / "strands_worker.py",
    },
    {
        "key": "pydantic",
        "name": "Pydantic AI",
        "colour": "green",
        "runner": "python",
        "module": "orchestra.workers.pydantic_worker",
        "file": PYTHON_WORKERS / "pydantic_worker.py",
    },
    {
        "key": "maf",
        "name": "Microsoft Agent Framework",
        "colour": "magenta",
        "runner": "python",
        "module": "orchestra.workers.maf_worker",
        "file": PYTHON_WORKERS / "maf_worker.py",
    },
    {
        "key": "agno",
        "name": "Agno",
        "colour": "yellow",
        "runner": "python",
        "module": "orchestra.workers.agno_worker",
        "file": PYTHON_WORKERS / "agno_worker.py",
    },
    {
        "key": "mastra",
        "name": "Mastra (TypeScript)",
        "colour": "blue",
        "runner": "node",
        "file": TS_WORKERS / "worker.ts",
    },
]


def _available(worker: dict) -> bool:
    if not worker["file"].exists():
        return False
    if worker["runner"] == "node":
        # tsx runs from node_modules
        return (TS_WORKERS / "node_modules").exists() and bool(shutil.which("npx"))
    return True


def discover(skip: tuple[str, ...] = ()) -> list[dict]:
    """The launchable workers, minus any skipped by key."""
    return [
        {**worker, "slug": worker["key"]}
        for worker in WORKERS
        if worker["key"] not in skip and _available(worker)
    ]


def launch_argv(worker: dict, task_id: int, board_path: Path) -> list[str]:
    """The command that runs one worker.

    ``sys.executable -m`` keeps the worker in this virtualenv. ``npx`` needs
    ``shutil.which`` because it is a ``.cmd`` file on Windows.
    """
    if worker["runner"] == "python":
        return [sys.executable, "-m", worker["module"], str(task_id), str(board_path)]
    return [shutil.which("npx") or "npx", "tsx", str(worker["file"]), str(task_id), str(board_path)]


def launch_cwd(worker: dict) -> str:
    return str(PROJECT_ROOT if worker["runner"] == "python" else TS_WORKERS)
