# file: good_old_helper.py
# Just some I/O and control helpers

# for type hinting
from __future__ import annotations

import json
from pathlib import Path


# [GLOBALS] =============================
# package root, parent of this script's parent directory
# i.e. This file at: ./promo_threshold_sweep/scripts/good_old_helper.py
# package root at: ./promo_threshold_sweep
package_root = Path(__file__).resolve().parents[1]
# [GLOBALS] ENDs ========================


# Configuration loader (with overrides)
def load_configuration() -> dict:
    # NOTE: this is the promo_threshold_sweep package configuration,
    #       not the THP submodule configuration
    # NOTE: supports "config.local.json" overrides
    config = {}
    for name in ("config.default.json", "config.local.json"):
        path = package_root / name
        if path.exists():
            values = json.loads(path.read_text())
            if not isinstance(values, dict):
                raise ValueError(f"Expected a JSON object in {path}")
            config.update(values)
    return config

# Good old pretty printing
def log(module: str, level: str, message: str) -> None:
    logging_colours = {"INFO": 34, "WARN": 33, "OK": 32, "ERROR": 31}
    print(f"\033[1;{logging_colours[level]}m[{module}] {level}\033[0m: {message}", flush = True)
