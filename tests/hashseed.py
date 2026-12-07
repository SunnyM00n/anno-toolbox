"""A function's output in processes of other string hash seeds: output that follows a set's order differs between them.

``outputs("tests.models.cfg.test_cfgbfg", "_scenario")`` imports the module in a new process per seed and returns what the
function (no arguments, returning a string) gave in each.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SEEDS = ("1", "2", "3")
RUNNER = "import importlib, sys; sys.stdout.write(getattr(importlib.import_module(sys.argv[1]), sys.argv[2])())"


def outputs(module: str, function: str, seeds: tuple[str, ...] = SEEDS) -> list[str]:
    """What ``module.function()`` returned in a process per hash seed of ``seeds``."""
    found = []
    for seed in seeds:
        python_path = os.pathsep.join([str(REPO), str(REPO / "src"), os.environ.get("PYTHONPATH", "")])
        env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": python_path}
        done = subprocess.run(
            [sys.executable, "-c", RUNNER, module, function],
            cwd=REPO,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
            check=False,
        )
        assert done.returncode == 0, done.stderr
        found.append(done.stdout)
    return found
