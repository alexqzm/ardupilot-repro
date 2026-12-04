"""Collect the .apj digests of the early runs of the study plan and compare them with the main run.

Usage: python3 ci/collect_repeats.py <early dir> <main results dir> <out dir>

<early dir> holds one sub-directory per workflow run, named by its run id, with the contents of
that run's ``results-all`` artifact. <main results dir> is results/study-2026-11. Writes
<out dir>/early-runs.csv (one row per target and early run) and <out dir>/summary.json
(pairs per target and totals). Exits with status 1 if any pair of digests differs.
"""
import csv
import glob
import json
import os
import sys


def rebuilt_digest(d):
    r = d.get("rebuilt")
    if isinstance(r, dict) and r.get("apj_sha256"):
        return r["apj_sha256"]
    return d.get("rebuilt_apj_sha256")


def load(root):
    out = {}
    for f in sorted(glob.glob(os.path.join(root, "**", "*.json"), recursive=True)):
        if f.endswith("_group.json") or f.endswith(".intoto.json") or os.path.basename(f) == "summary.json":
            continue
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict) or "group" not in d or "board" not in d:
            continue
        out[(d["group"], d["board"])] = rebuilt_digest(d)
    return out


early_dir, main_dir, out_dir = sys.argv[1:4]
main = load(main_dir)
runs = sorted(os.listdir(early_dir))
os.makedirs(out_dir, exist_ok=True)
rows = []
per_target = {}
for run in runs:
    for (group, board), digest in sorted(load(os.path.join(early_dir, run)).items()):
        rows.append({"run_id": run, "group": group, "board": board, "apj_sha256": digest or ""})
        if (group, board) in main:
            per_target.setdefault((group, board), []).append((run, digest))

with open(os.path.join(out_dir, "early-runs.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["run_id", "group", "board", "apj_sha256"])
    w.writeheader()
    w.writerows(rows)

pairs = mismatches = missing = 0
targets = {}
for (group, board), main_digest in sorted(main.items()):
    early = per_target.get((group, board), [])
    same = [run for run, dg in early if dg and dg == main_digest]
    diff = [run for run, dg in early if dg and dg != main_digest]
    none = [run for run, dg in early if not dg]
    pairs += len(same) + len(diff)
    mismatches += len(diff)
    missing += len(none)
    targets[f"{group}/{board}"] = {"main_apj_sha256": main_digest, "early_runs_same": same,
                                    "early_runs_different": diff, "early_runs_without_digest": none}

summary = {
    "early_runs": runs,
    "targets_in_main_run": len(main),
    "targets_with_early_results": sum(1 for t in targets.values() if t["early_runs_same"] or t["early_runs_different"]),
    "pairs": pairs,
    "pairs_different": mismatches,
    "early_results_without_digest": missing,
    "early_results_per_target": sorted({len(t["early_runs_same"]) + len(t["early_runs_different"]) for t in targets.values()}),
    "targets": targets,
}
json.dump(summary, open(os.path.join(out_dir, "summary.json"), "w"), indent=1, sort_keys=True)
print(json.dumps({k: v for k, v in summary.items() if k != "targets"}, indent=1))
sys.exit(1 if mismatches else 0)
