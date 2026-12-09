# file: collect_src.py
"""
Prepare private compilation sources
!!! THIS SCRIPTS COLLECTS source files ONLY !!!
!!! NO COMPILATION !!!
(source collected to the build folder)
NOTE: submodule unchanged
NOTE: we apply patch to it
"""

# for type hinting
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
from .good_old_helper import load_configuration, log

# [CONFIGURATION] =======================
# package root, parent of this script's parent directory
# i.e. This file at: ./promo_threshold_sweep/scripts/collect_src.py
# package root at: ./promo_threshold_sweep
from .good_old_helper import package_root
# source files to collect
source_files = ("commons.c", "commons.h", "cjson.c", "cjson.h",
                "thp_container.c", "thp_container.h",
                "thp_handler.c", "thp_handler.h",
                "evaluation/evaluation.c", "evaluation/evaluation.h")
exp_source_files = ("sweep.c")
patch_files = ("handler-triggers.patch")  # done in this order
# current module name, used by pretty print (log())
module_name = "SOURCE_COLLECTOR"
# [CONFIGURATION] ENDs ==================


def main() -> int:

    log(module_name, "INFO", "Script begin (source collector)")

    # parse args (CC, flags, ...)
    parser = argparse.ArgumentParser(description = __doc__)
    for name in ("cc", "cppflags", "cflags", "ldflags", "ldlibs"):
        parser.add_argument("--" + name, required = True)
    args = parser.parse_args()

    # collect `source_root` from experiment configuration
    # and resolve source path
    source = Path(package_root / load_configuration()["source_root"]).resolve()
    # submodule check
    if not (source / "src/thp_handler.c").is_file():
        log(module_name, "ERROR", f"Initialise the THP submodule first: {source}")
        raise Exception("STOP")

    # build target paths / paths; source paths
    build = package_root / "build"  # build output dir
    staged = build / "source"       # source files (copied over) under build output dir
    # read patches NOTE: [paths not bytes]
    patches = {name: package_root / "patches" / name for name in patch_files}
    # read all source files
    sources = {name: (source / "src" / name).read_bytes() for name in source_files}
    # add current experiment packages's source
    sources.update({name: (package_root / "src" / name).read_bytes() for name in exp_source_files})

    # Record exact content as well as Git revision,
    # since uncommitted changes also matter
    record = {
        "source_root": str(source), 
        "flags": vars(args),
        "source_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in sources.items()},
        "patch_sha256": {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in patches.items()},
        "preparer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "compiler": subprocess.run([*shlex.split(args.cc), "--version"], check = True,
                                   capture_output = True, text = True).stdout,
        "revision": subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                                   check = True, capture_output = True, text = True).stdout.strip()
    }
    # check if we built before
    stamp = build / "stamp.json"
    if stamp.exists() and \
       json.loads(stamp.read_text()) == record and \
       all((staged / name).is_file() for name in sources):
        log(module_name, "WARN", f"Previously collected build source exists, if necessary, delete {build} and try again")
        return 0

    # COPY OVER ALL source files
    for name, data in sources.items():
        destination = staged / name
        destination.parent.mkdir(parents = True, exist_ok = True)
        destination.write_bytes(data)

    # patch source first
    # NOTE: "-p2"  strip <2> leading path components
    #       a/src/thp_handler.c -> thp_handler.c
    # NOTE: Patch rejects are fatal, so 'check' is true
    #       If check is True and the exit code was non-zero, it raises a CalledProcessError
    for _ , path in patches.items:
        subprocess.run(["patch", "--batch", "--forward", "--fuzz=0", "--reject-file=-",
                        "-p2", "-i", str(path)], cwd = staged, check = True)

    # dump source preparation json
    temporary = stamp.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, indent = 2) + "\n")
    temporary.replace(stamp)

    # DONE
    log(module_name, "INFO", "Script DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
