# file: driver.py

"""
Schedule independent promotion-threshold samples and retain their raw measurements.
Plan mode only prints the schedule; running workloads requires an explicit invocation.
AI GENERATED SOURCE, USE WITH CARE
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import platform
import random
import signal
import subprocess
import sys
from good_old_helper import load_configuration, log, package_root

# [CONFIGURATION] =======================
# current module name, used by pretty print (log())
module_name = "SWEEP_DRIVER"
workload_names = ("chase", "matrix")
pattern_names = ("dense", "sparse", "random", "phase", "contiguous", "scattered")
policy_names = ("disabled", "always", "khugepaged")
pages_per_region = 512
# [CONFIGURATION] ENDs ==================


def save_json(path: Path, value: object) -> None:
    """
    Publish a complete manifest using a same-directory atomic rename.
    """
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent = 2, allow_nan = False) + "\n")
    temporary.replace(path)


def main() -> int:
    """
    Validate the experiment, print a plan or launch one unprivileged process per sample.
    """
    # These settings are flat; local values replace complete lists or scalar defaults.
    config = load_configuration()
    # Host settings written by the managed supervisor for every sample (as in the study's E2/E3).
    config.setdefault("defrag_scheme", "always")
    config.setdefault("use_zero_page", 0)
    parser = argparse.ArgumentParser(description = __doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--plan", action = "store_true")
    action.add_argument("--recover", action = "store_true")
    parser.add_argument("--binary", type = Path, default = package_root / "build/sweep")
    parser.add_argument("--results", type = Path, default = package_root / "results")
    parser.add_argument("--environment", choices = ("observe", "managed"))
    parser.add_argument("--enable-userfaultfd", action = "store_true", default = None)
    parser.add_argument("--workloads", nargs = "+", choices = workload_names)
    parser.add_argument("--patterns", nargs = "+", choices = pattern_names)
    parser.add_argument("--timings", nargs = "+", choices = ("overlap", "settled"))
    parser.add_argument("--trigger-modes", nargs = "+", choices = ("density", "run", "both"))
    parser.add_argument("--reference-policies", nargs = "*", choices = policy_names)
    parser.add_argument("--references-only", action = "store_true",
                        help = "schedule only the reference policies (no selective threshold pairs)")
    parser.add_argument("--thresholds", nargs = "+", type = int)
    parser.add_argument("--partial-pages", nargs = "+", type = int)
    for name in ("regions", "iterations", "repetitions", "seed", "wait-ms", "collapse-retries", "cpu"):
        parser.add_argument("--" + name, type = int)
    parser.add_argument("--timeout-seconds", type = float)
    args = parser.parse_args()
    # Keep plan output machine-readable; execution messages use the shared logger.
    if not args.plan:
        log(module_name, "INFO", "Script begin (sweep driver)")
    for name, value in vars(args).items():
        if name in config and value is not None:
            config[name] = value
    source = (package_root / config["source_root"]).resolve()
    # Recovery delegates to the original narrow supervisor; never duplicates its journal.
    if args.recover:
        returncode = subprocess.run(["sudo", sys.executable, "-I", "-B",
                                     str(source / "scripts/evaluation/environment.py"), "--recover"]).returncode
        log(module_name, "ERROR" if returncode else "INFO",
            f"Script failed (exit {returncode})" if returncode else "Script DONE")
        return returncode
    for name in ("regions", "iterations", "repetitions"):
        if type(config[name]) is not int or not 0 < config[name] <= sys.maxsize:
            parser.error(f"{name} must be a positive size")
    for name in ("seed", "wait_ms", "collapse_retries"):
        if type(config[name]) is not int or not 0 <= config[name] <= sys.maxsize:
            parser.error(f"{name} must be a nonnegative size")
    if config["wait_ms"] > 86400000 or config["seed"] + config["repetitions"] > sys.maxsize:
        parser.error("Wait or seed range is too large")
    for name, choices in (("workloads", workload_names), ("patterns", pattern_names),
                          ("trigger_modes", ("density", "run", "both")),
                          ("timings", ("overlap", "settled")), ("reference_policies", policy_names)):
        values = config[name]
        if not isinstance(values, list) or (not values and name != "reference_policies") or any(value not in choices for value in values):
            parser.error(f"Invalid {name}")
        config[name] = list(dict.fromkeys(values))
    for name in ("thresholds", "partial_pages"):
        values = config[name]
        if not isinstance(values, list) or not values or any(type(value) is not int or not 1 <= value <= pages_per_region for value in values):
            parser.error(f"{name} must contain page counts from 1 through {pages_per_region}")
        config[name] = sorted(set(values))
    references = config["reference_thresholds"]
    if not isinstance(references, list) or any(not isinstance(pair, list) or len(pair) != 2 or
        any(type(value) is not int or not 0 <= value <= pages_per_region for value in pair) or
        pair == [0, 0] for pair in references):
        parser.error("reference_thresholds must contain enabled density/run pairs")
    if config["defrag_scheme"] not in ("always", "defer", "defer+madvise", "madvise", "never") or config["use_zero_page"] not in (0, 1):
        parser.error("Invalid defrag_scheme or use_zero_page")
    if config["environment"] not in ("observe", "managed") or type(config["enable_userfaultfd"]) is not bool:
        parser.error("Invalid environment configuration")
    if config["environment"] == "observe" and config["enable_userfaultfd"]:
        parser.error("Enabling userfaultfd requires managed mode")
    if not isinstance(config["timeout_seconds"], (int, float)) or not math.isfinite(config["timeout_seconds"]) or config["timeout_seconds"] <= 0:
        parser.error("timeout_seconds must be finite and positive")
    if config["cpu"] is not None and (type(config["cpu"]) is not int or config["cpu"] not in os.sched_getaffinity(0)):
        parser.error("cpu must be in the process's allowed affinity set")

    # Deduplicate reference pairs already included in the requested sweep.
    pairs = set(tuple(pair) for pair in references)
    for threshold in config["thresholds"]:
        if "density" in config["trigger_modes"]:
            pairs.add((threshold, 0))
        if "run" in config["trigger_modes"]:
            pairs.add((0, threshold))
    if "both" in config["trigger_modes"]:
        pairs.update(itertools.product(config["thresholds"], repeat = 2))
    policies = [] if args.references_only else [("selective", density, run) for density, run in sorted(pairs)]
    policies.extend((policy, 0, 0) for policy in config["reference_policies"])
    schedule = []
    # Baselines run once per pattern/timing/repetition, not once per threshold pair.
    for repetition in range(config["repetitions"]):
        block = []
        for workload, pattern, timing in itertools.product(config["workloads"], config["patterns"], config["timings"]):
            selected = config["partial_pages"] if pattern in ("contiguous", "scattered") else [4 if pattern == "sparse" else pages_per_region]
            for pages, (policy, density, run) in itertools.product(selected, policies):
                mode = "reference" if policy != "selective" else "run" if density == 0 else "density" if run == 0 else "both"
                block.append({"workload": workload, "pattern": pattern, "timing": timing,
                              "pages": pages, "policy": policy, "density": density, "run": run,
                              "trigger_mode": mode, "repetition": repetition,
                              "seed": config["seed"] + repetition})
        random.Random(config["seed"] + repetition).shuffle(block)
        schedule.extend(block)
    if not schedule:
        parser.error("The selected configuration produces no samples")
    # Plan mode never imports the supervisor, builds sources or starts a workload.
    if args.plan:
        print(json.dumps({"config": config, "sample_count": len(schedule),
                          "counts_by_policy": dict(Counter(sample["policy"] for sample in schedule)),
                          "schedule": schedule}, indent = 2))
        return 0
    if os.geteuid() == 0:
        parser.error("Run as a normal user; only the environment supervisor uses sudo")
    binary = args.binary.resolve()
    if not binary.is_file() or not os.access(binary, os.X_OK):
        parser.error("Build the measurement program first with make build")
    # Import our established supervisor protocol from the THP submodule.
    sys.path.insert(0, str(source))
    from scripts.evaluation.driver import host_settings, interrupted, supervisor_reply, terminate_child_on_parent_death

    destination = args.results.resolve() / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ") + f"-{os.getpid()}")
    destination.mkdir(parents = True, exist_ok = False)
    for name in ("samples", "logs"):
        (destination / name).mkdir()
    stamp_path = binary.parent / "stamp.json"
    stamp = json.loads(stamp_path.read_text()) if stamp_path.exists() else None
    manifest = {"schema_version": 1, "config": config, "kernel": platform.uname()._asdict(),
                "cpu_affinity": sorted(os.sched_getaffinity(0)), "settings_before": host_settings(),
                "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(), "build": stamp,
                "source_revision": subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"], check = True,
                                                   capture_output = True, text = True).stdout.strip(),
                "source_status": subprocess.run(["git", "-C", str(source), "status", "--porcelain"], check = True,
                                                 capture_output = True, text = True).stdout,
                "driver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "samples": schedule, "complete": False, "restored": config["environment"] == "observe"}
    for index, sample in enumerate(schedule):
        sample.update(id = f"{index + 1:06d}", status = "pending")
    save_json(destination / "manifest.json", manifest)
    child = None
    supervisor = None
    failed = False
    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, interrupted)
    try:
        if config["environment"] == "managed":
            log(module_name, "WARN", "Managed mode temporarily changes host THP settings and affects other applications")
            # Authenticate with the terminal before attaching pipes to the supervisor.
            # NOPASSWD hosts may still refuse `sudo -v` (verifypw=all); probe non-interactively first.
            if subprocess.run(["sudo", "-n", "true"], capture_output = True).returncode != 0:
                subprocess.run(["sudo", "-v"], check = True)
            supervisor = subprocess.Popen(["sudo", "-n", sys.executable, "-I", "-B",
                                           str(source / "scripts/evaluation/environment.py")],
                                          stdin = subprocess.PIPE, stdout = subprocess.PIPE, text = True)
            if supervisor_reply(supervisor).get("ready") is not True:
                raise RuntimeError("Environment supervisor did not become ready")
        for sample in schedule:
            if supervisor is not None:
                # environment.py requires every key it writes; defrag and zero page are fixed per run.
                supervisor.stdin.write(json.dumps({"policy": sample["policy"],
                                                   "defrag_scheme": config["defrag_scheme"],
                                                   "use_zero_page": config["use_zero_page"],
                                                   "shrink_underused": 0,
                                                   "enable_userfaultfd": config["enable_userfaultfd"]}) + "\n")
                supervisor.stdin.flush()
                reply = supervisor_reply(supervisor)
                if reply.get("applied") != sample["policy"]:
                    raise RuntimeError("Environment supervisor rejected the requested policy")
            sample["settings"] = host_settings()
            result = destination / "samples" / (sample["id"] + ".json")
            command = [str(binary), "--results", str(result)]
            for name in ("workload", "pattern", "timing", "policy", "pages", "seed", "density", "run"):
                command.extend(["--" + name, str(sample[name])])
            for name in ("regions", "iterations", "wait_ms"):
                command.extend(["--" + name.replace("_", "-"), str(config[name])])
            command.extend(["--retries", str(config["collapse_retries"])])
            sample.update(command = command, status = "running", result = str(result.relative_to(destination)))
            save_json(destination / "manifest.json", manifest)
            log(module_name, "INFO", f"Sample {sample['id']}/{len(schedule)}: {sample['workload']} {sample['pattern']} {sample['policy']} {sample['density']}/{sample['run']}")
            try:
                with (destination / "logs" / (sample["id"] + ".log")).open("x") as output:
                    # Affinity is inherited before exec; parent-death protection avoids orphan workloads.
                    previous_affinity = os.sched_getaffinity(0)
                    try:
                        if config["cpu"] is not None:
                            os.sched_setaffinity(0, {config["cpu"]})
                        parent = os.getpid()
                        child = subprocess.Popen(command, stdout = output, stderr = subprocess.STDOUT,
                                                 start_new_session = True,
                                                 preexec_fn = lambda: terminate_child_on_parent_death(parent))
                    finally:
                        os.sched_setaffinity(0, previous_affinity)
                    returncode = child.wait(timeout = config["timeout_seconds"])
                sample["returncode"] = returncode
                if returncode != 0:
                    raise RuntimeError(f"Measurement program exited with {returncode}")
                data = json.loads(result.read_text())
                if data.get("complete") is not True or data.get("runtime_errno") != 0:
                    raise ValueError("Incomplete measurements or failed fault tracking")
                expected = {name: sample[name] for name in ("workload", "pattern", "timing", "policy", "pages", "seed", "density", "run")}
                expected.update(regions = config["regions"], iterations = config["iterations"],
                                wait_ms = config["wait_ms"], retries = config["collapse_retries"])
                if any(data.get(name) != value for name, value in expected.items()):
                    raise ValueError("Measurements do not match the scheduled sample")
                sample["status"] = "ok"
            except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
                sample.update(status = "failed", error = str(error))
                failed = True
                log(module_name, "ERROR", f"Sample {sample['id']}: {error}")
            finally:
                # Kill a timed-out workload before changing policy or restoring host settings.
                if child is not None:
                    if child.poll() is None:
                        os.killpg(child.pid, signal.SIGKILL)
                    child.wait()
                    child = None
            save_json(destination / "manifest.json", manifest)
        manifest["complete"] = True
    except (KeyboardInterrupt, OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        manifest["error"] = str(error)
        failed = True
        for sample in schedule:
            if sample["status"] == "running":
                sample.update(status = "interrupted", error = str(error))
        log(module_name, "ERROR", str(error))
    finally:
        # Block repeated termination signals while releasing the supervisor's lease.
        signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM, signal.SIGHUP})
        if child is not None:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGKILL)
            child.wait()
        if supervisor is not None:
            try:
                supervisor.stdin.close()
            except BrokenPipeError:
                pass
            try:
                manifest["restored"] = supervisor.wait(timeout = 30) == 0
            except subprocess.TimeoutExpired:
                manifest["restored"] = False
            if not manifest["restored"]:
                failed = True
                manifest["restoration_error"] = "Inspect the supervisor and use make recover before another managed run"
        manifest["settings_after"] = host_settings()
        manifest["all_samples_passed"] = manifest["complete"] and not failed
        save_json(destination / "manifest.json", manifest)
        log(module_name, "INFO", f"Results: {destination}")
    
    # DONE (report failures without implying a successful run).
    log(module_name, "ERROR" if failed else "INFO", "Script failed" if failed else "Script DONE")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
