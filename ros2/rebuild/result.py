"""Итог одной пересборки: сравнение с официальным пакетом, сведения об окружении, разбор diffoscope.

    python3 result.py <каталог результатов rebuild.sh> --status ok|prep_failed|build_failed ...
"""

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return default


def find(directory, prefix):
    """Пакет .deb или .ddeb с этим началом имени (не .buildinfo и не .changes)."""
    hits = sorted(p for p in glob.glob(os.path.join(directory, prefix + "*")) if p.endswith((".deb", ".ddeb")))
    return hits[0] if hits else None


def diffoscope(a, b, report):
    """Текстовый отчёт diffoscope (до 2 МБ); None, если diffoscope нет."""
    if not shutil.which("diffoscope"):
        return None
    subprocess.run(["diffoscope", "--text", report, "--max-text-report-size", "2000000",
                    "--exclude-directory-metadata", "no", a, b], capture_output=True, timeout=1800)
    return os.path.basename(report)


def compare(official, ours, out, name):
    if not official:
        return None
    if not ours:
        return {"official": sha256(official), "ours": None, "identical": False}
    a, b = sha256(official), sha256(ours)
    r = {"official": a, "ours": b, "identical": a == b, "official_size": os.path.getsize(official),
         "ours_size": os.path.getsize(ours)}
    if a != b:
        r["diffoscope"] = diffoscope(official, ours, os.path.join(out, f"diffoscope-{name}.txt"))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--status", required=True)
    ap.add_argument("--image")
    ap.add_argument("--image-digest")
    ap.add_argument("--ubuntu-snapshot")
    ap.add_argument("--prep-seconds", type=int)
    ap.add_argument("--build-seconds", type=int)
    a = ap.parse_args()
    out, io = a.out, os.path.join(a.out, "io")
    with open(os.path.join(io, "target.json"), encoding="utf-8") as f:
        t = json.load(f)
    deb, ver, arch, codename = t["deb"], t["version"], t["arch"], t["codename"]
    stamp = ver.rsplit(codename + ".", 1)[1]

    res = {"deb": deb, "version": ver, "snapshot": t["snapshot"], "ros_snapshot": t.get("ros_snapshot", t["snapshot"]),
           "arch": arch, "stratum": t.get("stratum"),
           "status": a.status, "image": a.image, "image_digest": a.image_digest,
           "ubuntu_snapshot": a.ubuntu_snapshot, "source_from": read(os.path.join(io, "source_from")),
           "entry_from": read(os.path.join(io, "entry_from")), "prep_seconds": a.prep_seconds,
           "env_seconds": int(read(os.path.join(io, "env_seconds"), "0") or 0),
           "build_seconds": a.build_seconds}

    deps = read(os.path.join(io, "builddeps.txt"))
    res["builddeps"] = len(deps.splitlines()) if deps else None
    inst = read(os.path.join(io, "installed.tsv"))
    if inst:
        rows = [ln.split("\t") for ln in inst.splitlines() if "\t" in ln]
        ros = [(p, v) for p, v in rows if p.startswith(f"ros-{t['distro']}-")]
        newer = []
        for p, v in ros:
            m = re.search(rf"{codename}\.(\d{{8}}\.\d{{6}})$", v)
            if m and m.group(1) > stamp:
                newer.append(f"{p}={v}")
        res["installed"] = len(rows)
        res["installed_ros"] = len(ros)
        res["installed_ros_built_later"] = len(newer)
        res["installed_ros_built_later_list"] = newer[:50]

    official_deb = os.path.join(out, "official", os.path.basename(t["filename"]))
    official_dbg = os.path.join(out, "official", os.path.basename(t["dbgsym"]["filename"])) if t.get("dbgsym") else None
    for run in ("run1", "run2"):
        d = os.path.join(io, run)
        if not os.path.isdir(d):
            continue
        ours_deb = find(d, f"{deb}_{ver}_")
        ours_dbg = find(d, f"{deb}-dbgsym_{ver}_")
        if run == "run1":
            res["deb"] = deb
            res["main"] = compare(official_deb, ours_deb, out, "deb")
            res["dbgsym"] = compare(official_dbg, ours_dbg, out, "dbgsym")
            res["identical"] = bool(res["main"] and res["main"]["identical"]) and \
                (res["dbgsym"] is None or res["dbgsym"]["identical"])
        else:
            r1 = find(os.path.join(io, "run1"), f"{deb}_{ver}_")
            res["repeat"] = {"identical_to_run1": bool(ours_deb and r1 and sha256(ours_deb) == sha256(r1)),
                             "identical_to_official": bool(ours_deb and sha256(ours_deb) == sha256(official_deb))}
            if ours_deb and r1 and sha256(ours_deb) != sha256(r1):
                res["repeat"]["diffoscope"] = diffoscope(r1, ours_deb, os.path.join(out, "diffoscope-run1-run2.txt"))
    r3, r4 = (find(os.path.join(io, r), f"{deb}_{ver}_") if os.path.isdir(os.path.join(io, r)) else None
              for r in ("run3", "run4"))
    if r3 and r4:
        res["hashseed"] = {"run3_identical_to_run4": sha256(r3) == sha256(r4),
                           "run3_identical_to_official": sha256(r3) == sha256(official_deb)}
        if sha256(r3) != sha256(r4):
            res["hashseed"]["diffoscope"] = diffoscope(r3, r4, os.path.join(out, "diffoscope-run3-run4.txt"))
    with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: res.get(k) for k in ("deb", "status", "identical", "source_from", "installed_ros_built_later")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
