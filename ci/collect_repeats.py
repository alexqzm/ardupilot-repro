"""Collect the .apj digests of the early runs of the study plan and compare them with the main run.

Usage: python3 ci/collect_repeats.py <early dir> <main results dir> <out dir>

<early dir> holds one sub-directory per workflow run, named by its run id, with the contents of
that run's ``results-all`` artifact and a RUN.json written by the evidence workflow (run id, head
commit of the tool, creation time, conclusion). <main results dir> is results/study-2026-11.

Only <early dir>/<run>/<plan>/ is read, <plan> being the name of <main results dir>. Until commit
cadd1de the rebuild workflow uploaded the whole results/ folder of the checkout, so the artifacts of
the first three early runs also carry results committed to the repository before the run (the
zlib-ng variant in results/zlib-ng/study-2026-11/Copter-4.7.2/), which are not results of that run.

Writes <out dir>/early-runs.csv (one row per target and early run, with the tool commit, the
digests and the build conditions recorded by the tool) and <out dir>/summary.json (pairs per
target, per run and in total; for every pair whose digests differ, the recorded fields in which
the two results differ). A pair is an early result with a digest and the main-run result of the
same target. Differences are reported, not treated as an error: the early runs used earlier
versions of the tool, and a difference has to be explained, not hidden.
"""
import csv
import glob
import json
import os
import sys

# Fields that differ between any two runs and say nothing about the build itself.
VOLATILE = {"started", "finished", "build_seconds", "configure_seconds", "plan_sha256"}


def rebuilt_digest(d):
    r = d.get("rebuilt")
    if isinstance(r, dict) and r.get("apj_sha256"):
        return r["apj_sha256"]
    return d.get("rebuilt_apj_sha256")


def nested(d, *keys):
    for k in keys:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d


def flat(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = prefix + k
        if isinstance(v, dict):
            out.update(flat(v, key + "."))
        else:
            out[key] = v
    return out


def load(root):
    out = {}
    for f in sorted(glob.glob(os.path.join(root, "**", "*.json"), recursive=True)):
        name = os.path.basename(f)
        if name.endswith("_group.json") or name.endswith(".intoto.json") or name in ("summary.json", "RUN.json"):
            continue
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict) or "group" not in d or "board" not in d:
            continue
        out[(d["group"], d["board"])] = d
    return out


def run_info(path):
    try:
        return json.load(open(os.path.join(path, "RUN.json")))
    except (OSError, ValueError):
        return {}


early_dir, main_dir, out_dir = sys.argv[1:4]
plan = os.path.basename(os.path.normpath(main_dir))
main = load(main_dir)
runs = sorted(r for r in os.listdir(early_dir) if os.path.isdir(os.path.join(early_dir, r)))
os.makedirs(out_dir, exist_ok=True)

FIELDS = ["run_id", "tool_commit", "group", "board", "verdict", "apj_sha256", "image_sha256",
          "image_size", "python_zlib", "src_path", "out_dir", "toolchain_dir", "build_commit",
          "firmware_version"]
rows = []
early = {}
info = {}
for run in runs:
    info[run] = run_info(os.path.join(early_dir, run))
    for (group, board), d in sorted(load(os.path.join(early_dir, run, plan)).items()):
        early.setdefault((group, board), []).append((run, d))
        rows.append({
            "run_id": run,
            "tool_commit": (info[run].get("head_sha") or "")[:7],
            "group": group,
            "board": board,
            "verdict": d.get("verdict") or d.get("result") or "",
            "apj_sha256": rebuilt_digest(d) or "",
            "image_sha256": nested(d, "rebuilt", "image_sha256") or "",
            "image_size": nested(d, "rebuilt", "image_size") or "",
            "python_zlib": d.get("python_zlib") or "",
            "src_path": d.get("src_path") or "",
            "out_dir": d.get("out_dir") or "",
            "toolchain_dir": d.get("toolchain_dir") or "",
            "build_commit": d.get("build_commit") or "",
            "firmware_version": d.get("firmware_version") or "",
        })

with open(os.path.join(out_dir, "early-runs.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows)

pairs = different = missing = 0
per_run = {run: {"tool_commit": (info[run].get("head_sha") or "")[:7], "results": 0, "pairs": 0,
                 "different": 0, "without_digest": 0} for run in runs}
targets = {}
differences = []
for (group, board), m in sorted(main.items()):
    main_digest = rebuilt_digest(m)
    same, diff, none = [], [], []
    for run, d in early.get((group, board), []):
        digest = rebuilt_digest(d)
        per_run[run]["results"] += 1
        if not digest:
            none.append(run)
            per_run[run]["without_digest"] += 1
            continue
        per_run[run]["pairs"] += 1
        if digest == main_digest:
            same.append(run)
            continue
        diff.append(run)
        per_run[run]["different"] += 1
        fm, fe = flat(m), flat(d)
        changed = {k: {"main": fm.get(k), "early": fe.get(k)}
                   for k in sorted(set(fm) | set(fe))
                   if k not in VOLATILE and fm.get(k) != fe.get(k)}
        differences.append({"target": f"{group}/{board}", "run_id": run,
                            "tool_commit": per_run[run]["tool_commit"],
                            "main_apj_sha256": main_digest, "early_apj_sha256": digest,
                            "fields_that_differ": changed})
    pairs += len(same) + len(diff)
    different += len(diff)
    missing += len(none)
    targets[f"{group}/{board}"] = {"main_apj_sha256": main_digest, "early_runs_same": same,
                                    "early_runs_different": diff, "early_runs_without_digest": none}

summary = {
    "early_runs": {run: {**info[run], **per_run[run]} for run in runs},
    "targets_in_main_run": len(main),
    "targets_with_early_results": sum(1 for t in targets.values() if t["early_runs_same"] or t["early_runs_different"]),
    "pairs": pairs,
    "pairs_same": pairs - different,
    "pairs_different": different,
    "early_results_without_digest": missing,
    "early_results_per_target": sorted({len(t["early_runs_same"]) + len(t["early_runs_different"]) for t in targets.values()}),
    "differences": differences,
    "targets": targets,
}
json.dump(summary, open(os.path.join(out_dir, "summary.json"), "w"), indent=1, sort_keys=True)
print(json.dumps({k: v for k, v in summary.items() if k not in ("targets", "differences")}, indent=1))
for x in differences:
    print(x["target"], x["run_id"], x["tool_commit"], x["early_apj_sha256"][:12], "->", x["main_apj_sha256"][:12])
    for k, v in x["fields_that_differ"].items():
        print("   ", k, ":", str(v["early"])[:90], "|", str(v["main"])[:90])
