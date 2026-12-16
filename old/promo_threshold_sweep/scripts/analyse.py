# file: analyse.py

"""
Summarise a single sweep run and draw portable SVG coverage/performance plots.
AI GENERATED SOURCE, USE WITH CARE
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import statistics
from good_old_helper import log

# [CONFIGURATION] =======================
# current module name, used by pretty print (log())
module_name = "SWEEP_ANALYSER"
group_fields = ("workload", "pattern", "pages", "timing", "policy", "trigger_mode", "density", "run")
timing_fields = ("setup_ns", "population_ns", "wait_ns", "settle_ns", "steady_ns", "drain_ns", "total_ns", "active_ns", "collapse_ns")
colours = {"density": "#1261a0", "run": "#b14d00", "both": "#8235a6", "reference": "#247242"}
# [CONFIGURATION] ENDs ==================


def main() -> int:

    log(module_name, "INFO", "Script begin (sweep analyser)")

    # SVG rendering needs no graphical display or interactive window.
    import matplotlib
    matplotlib.use("svg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    parser = argparse.ArgumentParser(description = __doc__)
    parser.add_argument("--run-dir", type = Path, required = True)
    args = parser.parse_args()
    destination = args.run_dir.resolve()
    manifest = json.loads((destination / "manifest.json").read_text())
    groups = {}
    # Retain pending and failed samples in denominators rather than hiding them.
    for sample in manifest["samples"]:
        key = tuple(sample[name] for name in group_fields)
        group = groups.setdefault(key, {"scheduled": 0, "successful": 0, "statuses": {}, "values": {}})
        group["scheduled"] += 1
        status = sample["status"]
        group["statuses"][status] = group["statuses"].get(status, 0) + 1
        if status != "ok":
            continue
        path = (destination / sample["result"]).resolve()
        if not path.is_relative_to(destination / "samples"):
            raise ValueError("Sample path escapes its results directory")
        data = json.loads(path.read_text())
        if data.get("complete") is not True or data.get("runtime_errno") != 0:
            raise ValueError(f"Invalid measurements: {path}")
        if any(data.get(name) != sample[name] for name in group_fields if name != "trigger_mode"):
            raise ValueError(f"Sample identity mismatch: {path}")
        group["successful"] += 1
        values = {name: data[name] for name in timing_fields}
        values.update({name: data[name] for name in ("fault_events", "distinct_pages", "collapse_attempts",
                                                    "collapse_failures", "promoted_regions", "failed_regions",
                                                    "pending_before_steady")})
        values["steady_ns_per_operation"] = data["steady_ns"] / data["operations"]
        # Arena-only coverage excludes metadata and unrelated process allocations.
        for memory in data["memory"]:
            if memory["errno"] == 0:
                prefix = memory["phase"]
                values[prefix + "_rss_kib"] = memory["rss_kib"]
                values[prefix + "_huge_kib"] = memory["huge_kib"]
                values[prefix + "_huge_fraction"] = memory["huge_kib"] * 1024 / (data["regions"] * data["region_bytes"])
        for counter in data["perf"]:
            if counter["errno"] == 0 and counter["time_running"] > 0:
                values[counter["event"] + "_scaled"] = counter["raw"] * counter["time_enabled"] / counter["time_running"]
        for name, value in values.items():
            group["values"].setdefault(name, []).append(value)
    rows = []
    # Every metric includes its own count because memory/perf availability can differ.
    for key, group in sorted(groups.items()):
        row = dict(zip(group_fields, key))
        row.update(scheduled = group["scheduled"], successful = group["successful"], statuses = group["statuses"], metrics = {})
        for name, values in group["values"].items():
            median = statistics.median(values)
            row["metrics"][name] = {"median": median, "min": min(values), "max": max(values),
                                    "mad": statistics.median(abs(value - median) for value in values),
                                    "count": len(values)}
        rows.append(row)
    build = manifest.get("build") or {}
    instrumented = "sanitize" in json.dumps(build.get("flags", {}))
    controlled = manifest["config"]["environment"] == "managed" and manifest.get("restored") is True
    # Descriptive comparisons require known build provenance and controlled host policies.
    for row in rows:
        if not controlled or instrumented or not build or row["successful"] == 0:
            continue
        baseline = next((other for other in rows if other["policy"] == "disabled" and other["successful"] and
                         all(other[name] == row[name] for name in ("workload", "pattern", "pages", "timing"))), None)
        if baseline and row["metrics"]["steady_ns_per_operation"]["median"] > 0:
            row["steady_speedup_vs_disabled"] = (baseline["metrics"]["steady_ns_per_operation"]["median"] /
                                                   row["metrics"]["steady_ns_per_operation"]["median"])
    summary = {"schema_version": 1, "complete": manifest["complete"], "controlled_host_policies": controlled,
               "instrumented_build": instrumented, "groups": rows,
               "notes": ["Medians, ranges and median absolute deviations are descriptive, not significance tests.",
                         "Both triggers use OR. Run thresholds greater than or equal to density are redundant.",
                         "Settled mode drains the selective worker; khugepaged completion is never guaranteed.",
                         "Memory snapshots and perf setup may allow promotion to progress before steady work.",
                         "active_ns includes setup, population, settling, steady work and draining; observation waits are separate.",
                         "Failed or unavailable measurements are not replaced by zero."]}
    (destination / "summary.json").write_text(json.dumps(summary, indent = 2, allow_nan = False) + "\n")
    flattened = []
    for row in rows:
        flat = {name: row[name] for name in group_fields}
        flat.update(scheduled = row["scheduled"], successful = row["successful"])
        for name, metrics in row["metrics"].items():
            for statistic, value in metrics.items():
                flat[name + "_" + statistic] = value
        if "steady_speedup_vs_disabled" in row:
            flat["steady_speedup_vs_disabled"] = row["steady_speedup_vs_disabled"]
        flattened.append(flat)
    with (destination / "summary.csv").open("w", newline = "") as stream:
        fields = list(group_fields) + sorted({name for row in flattened for name in row} - set(group_fields))
        writer = csv.DictWriter(stream, fieldnames = fields)
        writer.writeheader()
        writer.writerows(flattened)

    # Each chart compares a single workload/layout/timing; SVG IDs identify every pair.
    figures = destination / "figures"
    figures.mkdir(exist_ok = True)
    panels = {}
    for row in rows:
        if "before_steady_huge_fraction" not in row["metrics"] or "steady_ns_per_operation" not in row["metrics"]:
            continue
        key = tuple(row[name] for name in ("workload", "pattern", "pages", "timing"))
        panels.setdefault(key, []).append(row)
    for key, points in panels.items():
        figure, axes = plt.subplots(figsize = (9, 6), layout = "constrained")
        # Keep the trigger colours consistent between panels.
        labelled = set()
        for row in points:
            mode = row["trigger_mode"]
            label = mode if mode not in labelled else "_nolegend_"
            point = axes.scatter(row["metrics"]["before_steady_huge_fraction"]["median"],
                                 row["metrics"]["steady_ns_per_operation"]["median"],
                                 color = colours[mode], alpha = 0.7, label = label)
            point.set_gid(f"{row['policy']}-{mode}-density-{row['density']}-run-{row['run']}")
            labelled.add(mode)
        # Plot fractions as percentages and retain the zero cost baseline.
        axes.set_title(" / ".join(str(value) for value in key) + "\nMedian steady cost versus huge-page coverage")
        axes.set_xlabel("Arena covered by huge pages before steady work")
        axes.set_ylabel("ns per operation (lower is better)")
        axes.set_xlim(-0.02, 1.02)
        axes.set_ylim(bottom = 0)
        axes.xaxis.set_major_formatter(PercentFormatter(xmax = 1))
        axes.grid(axis = "y", alpha = 0.3)
        axes.set_axisbelow(True)
        axes.legend(title = "Promotion trigger")
        # Save a standalone vector figure and release its plotting resources.
        try:
            figure.savefig(figures / ("-".join(str(value) for value in key) + ".svg"), format = "svg")
        finally:
            plt.close(figure)
    log(module_name, "INFO", f"Summaries and figures: {destination}")
    
    # DONE
    log(module_name, "INFO", "Script DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
