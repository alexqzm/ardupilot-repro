"""Summary of the results: shares of reproducible firmware by group and in the sample, build environment, diagnosis of mismatches."""
from __future__ import annotations

import math
from collections import Counter
from pathlib import Path

from .diagnose import host_dirs, located
from .util import rjson

VERDICTS = ("reproducible", "image-identical", "not-reproducible", "error")
VERDICT_LABEL = {"reproducible": "bit-identical", "image-identical": "image identical",
                 "not-reproducible": "different", "error": "error"}
CAUSE_LABEL = {"romfs-compression": "ROMFS compressed by another zlib implementation",
               "build-path": "build directory paths in the image: other source, build or toolchain directories",
               "romfs-compression+build-path": "ROMFS compression and build directory paths in the image",
               "unknown": "not established", "unavailable": "diagnosis unavailable"}
# run variants: results/<variant>/<plan>/… — the same build with one changed condition
VARIANT_LABEL = {"zlib-ng": "Python with zlib-ng instead of classic zlib",
                 "build-path": "tree at the build server's path, out-of-tree build (waf --out)",
                 "server-layout": "tree, build directory and toolchain at the build server's paths"}


def load(results: Path, plan_name: str) -> list:
    root = Path(results) / plan_name
    return [rjson(p) for p in sorted(root.glob("*/*.json"))
            if not p.name.startswith("_") and not p.name.endswith((".intoto.json", ".sigstore.json"))]


def environments(results: Path, plan_name: str) -> dict:
    root = Path(results) / plan_name
    return {p.parent.name: rjson(p) for p in sorted(root.glob("*/_group.json"))}


def variants(results: Path, plan_name: str) -> dict:
    """{variant: rows} for the directories results/<variant>/<plan>, except the main results/<plan>."""
    root = Path(results)
    if not root.is_dir():
        return {}
    return {d.name: load(d, plan_name) for d in sorted(root.iterdir())
            if d.is_dir() and d.name != plan_name and (d / plan_name).is_dir()}


def wilson(k: int, n: int, z: float = 1.959964) -> tuple:
    """95% Wilson confidence interval for the proportion k/n."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - h) / d), min(1.0, (c + h) / d))


def ok(r: dict) -> bool:
    return r["verdict"] in ("reproducible", "image-identical")


def summary(plan: dict, rows: list) -> dict:
    by_group = {}
    for g in plan["groups"]:
        rs = [r for r in rows if r["group"] == g["id"]]
        c = Counter(r["verdict"] for r in rs)
        by_group[g["id"]] = {"planned": len(g["targets"]), "done": len(rs), **{v: c.get(v, 0) for v in VERDICTS},
                             "build_from": g["build_from"], "tag_commit": g["tag_commit"],
                             "build_commits": sorted({t["build_commit"] for t in g["targets"]})}
    release = [r for r in rows if r["build_from"] == "release" and r["verdict"] != "error"]
    sample = [r for r in release if r["role"] == "sample"]
    k = sum(ok(r) for r in sample)
    lo, hi = wilson(k, len(sample))
    # official files are counted over the release groups: the "from tag" group is compared with the same files
    official = [r for r in rows if r["build_from"] == "release"]
    checked = [r["romfs_official"] for r in official if "compressed" in r.get("romfs_official", {})]
    packed = [c for c in checked if c["compressed"]]
    with_paths = [r for r in official if "tree" in r.get("paths_official", {})]
    pathful = [r for r in with_paths if located(r["paths_official"])]
    by_file = [r for r in pathful if any(p.startswith("/") for p in r["paths_official"]["prefixes"])]
    by_debug = [r for r in pathful if host_dirs(r["paths_official"])]
    return {"groups": by_group,
            "release": {"n": len(release), **{v: sum(r["verdict"] == v for r in release) for v in VERDICTS[:3]}},
            # bounds are kept unrounded and rounded once by _pct on output. Rounding to 4 digits here rounded
            # twice: for 46 of 48 the upper bound 0.98849… became 0.9885 and then 98.9% instead of 98.8%.
            "sample": {"n": len(sample), "ok": k, "wilson95": [lo, hi]},
            "romfs_official": {"checked": len(checked), "with_compressed": len(packed),
                               "local_zlib_all_equal": sum(c["local_zlib_all_equal"] for c in packed),
                               "zlib_ng_differs": sum(c.get("zlib_ng_differs") is True for c in packed),
                               "zlib": sorted({c["zlib"] for c in packed}), "zlib_ng": sorted({str(c.get("zlib_ng")) for c in packed})},
            "paths_official": {"checked": len(with_paths), "located": len(pathful),
                               "file_macro": {"n": len(by_file), "boards": sorted({r["board"] for r in by_file}),
                                              "groups": sorted({r["group"] for r in by_file}),
                                              "roots": sorted({p for r in by_file for p in r["paths_official"]["prefixes"]
                                                               if p.startswith("/")})},
                               "debug_info": {"n": len(by_debug), "boards": sorted({r["board"] for r in by_debug}),
                                              "groups": sorted({r["group"] for r in by_debug}),
                                              "dirs": sorted({d for r in by_debug for d in host_dirs(r["paths_official"])})},
                               "reproducible": sum(ok(r) for r in pathful)},
            "causes": dict(Counter(r.get("diagnosis", {}).get("cause", "unknown") for r in official
                                   if r["verdict"] == "not-reproducible")),
            "errors": sum(r["verdict"] == "error" for r in rows)}


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def _dirs(r: dict, main: dict = None) -> str:
    if not r.get("src_path"):
        return "—"
    out = f"`--out {r['out_dir']}`" if r.get("out_dir") else "build/ in the tree"
    tc = ""
    if r.get("toolchain_dir") and (main or {}).get("toolchain_dir") != r["toolchain_dir"]:
        tc = f"; toolchain `{r['toolchain_dir']}`"
    return f"`{r['src_path']}`; {out}{tc}"


def markdown(plan: dict, plan_name: str, rows: list, envs: dict = None, varied: dict = None) -> str:
    """varied: run variants {name: rows} (see variants)."""
    s = summary(plan, rows)
    L = [f"# Results: {plan_name}", "",
         f"Plan [`plans/{plan_name}.json`](../plans/{plan_name}.json): {len(plan['groups'])} groups, "
         f"{sum(len(g['targets']) for g in plan['groups'])} builds; firmware.ardupilot.org manifest snapshot "
         f"SHA-256 `{plan['manifest']['sha256'][:16]}…`; toolchain {plan['toolchain']}. This file is generated by "
         f"`aprepro report plans/{plan_name}.json --md docs/results.md --readme README.md`; the method is described "
         f"in [`docs/methodology.md`](methodology.md).", ""]
    if not rows:
        return "\n".join(L + ["No results yet: run the rebuild workflow."]) + "\n"
    rel = s["release"]
    L += ["## Summary", "",
          f"Builds from the commit named in the official files: {rel['n']}. Bit-identical .apj files: "
          f"{rel['reproducible']}; identical images only: {rel['image-identical']}; different: "
          f"{rel['not-reproducible']}. Build or download errors: {s['errors']}.", ""]
    sm = s["sample"]
    if sm["n"]:
        L += [f"Random part of the sample: {sm['ok']} of {sm['n']} reproducible; 95% Wilson interval for the share "
              f"of reproducible firmware in the releases of the plan: {_pct(sm['wilson95'][0])} to "
              f"{_pct(sm['wilson95'][1])}.", ""]
    ro = s["romfs_official"]
    if ro["checked"]:
        L += [f"Compressed ROMFS files are present in {ro['with_compressed']} of {ro['checked']} checked official "
              f"firmware files. The official ROMFS blocks equal the output of the run environment's zlib "
              f"({', '.join(ro['zlib'])}) in {ro['local_zlib_all_equal']} of them; zlib-ng "
              f"({', '.join(ro['zlib_ng'])}) would produce a different stream in at least one block in "
              f"{ro['zlib_ng_differs']}, so firmware built with it would not match the official files.", ""]
    po = s["paths_official"]
    if po["checked"]:
        if po["located"]:
            fm, dbg = po["file_macro"], po["debug_info"]
            parts = []
            if fm["n"]:
                parts.append(f"absolute source paths through `__FILE__` (tree root "
                             f"{', '.join(f'`{p}`' for p in fm['roots'])}) in {fm['n']}: boards "
                             f"{', '.join(fm['boards'])}, groups {', '.join(fm['groups'])}")
            if dbg["n"]:
                parts.append(f"debug data with build and toolchain directories in {dbg['n']}: boards "
                             f"{', '.join(dbg['boards'])}, groups {', '.join(dbg['groups'])}")
            L += [f"Directory paths of the build server are embedded in {po['located']} of {po['checked']} checked "
                  f"official firmware files: {'; '.join(parts)}. Of these, {po['reproducible']} matched with the "
                  f"documented rebuild.", ""]
        else:
            L += [f"None of the {po['checked']} checked official firmware files contains build directory paths.", ""]
    if varied:
        bad_rel = {(r["group"], r["board"]) for r in rows if r["build_from"] == "release" and r["verdict"] == "not-reproducible"}
        fixed = {(r["group"], r["board"]) for vr in varied.values() for r in vr if ok(r)} & bad_rel
        if bad_rel:
            L += [f"Rebuilds with a changed condition (section \"Causes confirmed by variant rebuilds\") reproduced "
                  f"{len(fixed)} of the {len(bad_rel)} mismatching release firmware files.", ""]
    L += ["## By group", "",
          "| Group | Built from | Boards in release | Planned | Bit-identical | Image only | Different | Error |",
          "|---|---|---|---|---|---|---|---|"]
    for g in plan["groups"]:
        x = s["groups"][g["id"]]
        src = "tag" if g["build_from"] == "tag" else "release commit"
        commits = ", ".join(f"`{c[:8]}`" for c in x["build_commits"])
        L.append(f"| {g['id']} | {src} {commits} | {g['boards_in_release']} | {x['planned']} | {x['reproducible']} | "
                 f"{x['image-identical']} | {x['not-reproducible']} | {x['error']} |")
    L += ["", "## Release, tag and metadata", "",
          "The commit of the release tag is compared with the commit that the official files were built from "
          "(manifest and git-version.txt), and the release type in firmware-version.txt with the type embedded in "
          "the image (AP_FWVersion).", "",
          "| Group | Tag commit | Build commit | firmware-version.txt | In the image |", "|---|---|---|---|---|"]
    for g in plan["groups"]:
        if g["build_from"] != "release":
            continue
        r = next((r for r in rows if r["group"] == g["id"] and r.get("official")), None)
        if r is None:
            continue
        fw = (r["official"].get("fwversion") or {})
        built = {r["manifest_commit"], r.get("git_version_commit")} - {None}
        commit = ", ".join(f"`{c[:8]}`" for c in sorted(built))
        mark = "" if built == {g["tag_commit"]} else " ≠ tag"
        txt = r.get("firmware_version") or "—"
        typ = f"{fw.get('version', '—')} {fw.get('fw_type', '')}".strip()
        mark2 = "" if not fw or txt.endswith("_" + fw.get("fw_type", "")) else " ≠ file"
        L.append(f"| {g['id']} | `{(g['tag_commit'] or '—')[:8]}` | {commit}{mark} | {txt} | {typ}{mark2} |")
    if envs:
        L += ["", "## Build environment", "", "| Group | Python | zlib | Compiler | Cores | CI run |",
              "|---|---|---|---|---|---|"]
        for gid, e in envs.items():
            run = e.get("github_run") or "—"
            L.append(f"| {gid} | {e.get('python')} | {e.get('python_zlib', '—')} | {e['toolchain'].get('gcc', '—')} | "
                     f"{e.get('cpus')} | {run} |")
    L += ["", "## Boards", "",
          "| Group | Board | Role | Result | Image SHA-256 | ROMFS compressed/total | Changed by zlib-ng | Build, s |",
          "|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["group"], r["role"] != "panel", r["board"])):
        off = r.get("official", {})
        # boards whose firmware runs entirely from external flash (SPRacingH7) have an empty internal image: show extf
        sha = off.get("image_sha256", "")[:12] if off.get("image_size") or "extf_sha256" not in off \
            else "extf " + off["extf_sha256"][:12]
        rf = r.get("romfs") or {}
        romfs = f"{rf['compressed']}/{rf['files']}" if "files" in rf else "—"
        ng = (r.get("romfs_official") or {}).get("zlib_ng_differs")
        ng = "—" if ng is None else ("yes" if ng else "no")
        L.append(f"| {r['group']} | {r['board']} | {'panel' if r['role'] == 'panel' else 'sample'} | "
                 f"{VERDICT_LABEL[r['verdict']]} | `{sha}` | {romfs} | {ng} | {r.get('build_seconds', '—')} |")
    bad = [r for r in rows if r["verdict"] == "not-reproducible"]
    if bad:
        L += ["", "## Mismatches", ""]
        for r in bad:
            d = r.get("image_diff") or r.get("extf_diff") or {}
            dg = r.get("diagnosis", {})
            extra = []
            if r["official"].get("git_identity") != r["rebuilt"].get("git_identity"):
                extra.append(f"git_identity {r['official']['git_identity']} → {r['rebuilt']['git_identity']}")
            other_commit = r["build_from"] == "tag" and r["build_commit"] != r["manifest_commit"]
            if other_commit:
                extra.append(f"built from the tag: commit `{r['build_commit'][:8]}` instead of "
                             f"`{r['manifest_commit'][:8]}` of the official build")
            if dg:
                cause = "no other cause found" if other_commit and dg.get("cause") == "unknown" \
                    else CAUSE_LABEL.get(dg.get("cause"), dg.get("cause"))
                extra.append(f"diagnosis: {cause}; symbols of different size "
                             f"{dg.get('size_diff_count', '—')}; build zlib {dg.get('zlib', r.get('python_zlib', '—'))}")
                bp = dg.get("build_paths") or {}
                if located(bp.get("official") or {}) or located(bp.get("rebuilt") or {}):
                    fmt = lambda x: ", ".join(f"`{p}`" for p in x["prefixes"]) or "none"
                    extra.append(f"tree root in the image paths: {fmt(bp['official'])} → {fmt(bp['rebuilt'])}")
                    if host_dirs(bp["official"]) or host_dirs(bp["rebuilt"]):
                        extra.append(f"build and toolchain directories in the image: {len(host_dirs(bp['official']))} → "
                                     f"{len(host_dirs(bp['rebuilt']))}")
            L.append(f"- **{r['group']} / {r['board']}**: differing regions {d.get('regions', '—')}, bytes "
                     f"{d.get('differing_bytes', '—')}; .apj fields: {', '.join(r['meta_diff']) or 'none'}"
                     + "".join(f"; {x}" for x in extra))
    if varied:
        main = {(r["group"], r["board"]): r for r in rows}
        L += ["", "## Causes confirmed by variant rebuilds", "",
              "The same boards rebuilt with a changed condition (the interpreter's zlib; the source, build and "
              "toolchain directories); the results are in `results/<variant>/`.", "",
              "| Variant | Group | Board | Main run | Variant | zlib | Directories |",
              "|---|---|---|---|---|---|---|"]
        for name, vrows in varied.items():
            for r in sorted(vrows, key=lambda r: (r["group"], r["board"])):
                m = main.get((r["group"], r["board"]))
                L.append(f"| {VARIANT_LABEL.get(name, name)} | {r['group']} | {r['board']} | "
                         f"{VERDICT_LABEL[m['verdict']] if m else '—'} | {VERDICT_LABEL[r['verdict']]} | "
                         f"{r.get('python_zlib', '—')} | {_dirs(r, m)} |")
    errs = [r for r in rows if r["verdict"] == "error"]
    if errs:
        L += ["", "## Errors", ""]
        L += [f"- {r['group']} / {r['board']} (stage {r.get('stage')}): {r['error'].splitlines()[0][:200]}" for r in errs]
    return "\n".join(L) + "\n"


README_BEGIN, README_END = "<!-- results:begin -->", "<!-- results:end -->"


def readme_block(plan: dict, rows: list) -> str:
    """Short summary for the README: totals and a table by group."""
    s = summary(plan, rows)
    if not rows:
        return "No results yet."
    rel, sm = s["release"], s["sample"]
    L = [f"Official firmware files rebuilt from the release commits: {rel['n']}; bit-identical: "
         f"{rel['reproducible']}, identical images only: {rel['image-identical']}, different: "
         f"{rel['not-reproducible']}" + (f"; errors: {s['errors']}" if s["errors"] else "") + "."]
    if sm["n"]:
        L.append(f"Random part of the sample: {sm['ok']} of {sm['n']} reproducible, 95% Wilson interval "
                 f"{_pct(sm['wilson95'][0])} to {_pct(sm['wilson95'][1])}.")
    L += ["", "| Group | Built from | Bit-identical | Image only | Different | Error |", "|---|---|---|---|---|---|"]
    for g in plan["groups"]:
        x = s["groups"][g["id"]]
        src = "tag" if g["build_from"] == "tag" else "release commit"
        L.append(f"| {g['id']} | {src} | {x['reproducible']} | {x['image-identical']} | {x['not-reproducible']} | "
                 f"{x['error']} |")
    return "\n".join(L)


def readme_with_block(readme: str, block: str) -> str:
    head, sep, rest = readme.partition(README_BEGIN)
    _old, sep2, tail = rest.partition(README_END)
    if not sep or not sep2:
        raise ValueError(f"the README has no markers {README_BEGIN} … {README_END}")
    return head + README_BEGIN + "\n" + block + "\n" + README_END + tail
