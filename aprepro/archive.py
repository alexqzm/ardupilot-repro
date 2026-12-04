"""Consistency of the firmware server's archive with the release tags.

For a stable release of a vehicle, compares the git-sha of every .apj file of the release in the manifest
with the commit of the tag <Vehicle>-<version>. A difference means that the archive and the tag name
different commits: for example, the tag was moved on a re-release but the board firmware was not rebuilt
(Copter 4.6.3).
"""
from __future__ import annotations

from collections import Counter


def check(manifest, releases: list, tags: dict) -> list:
    """releases: [(vehicle, version)], tags: {"Vehicle-version": commit}; one row per release."""
    rows = []
    for vehicle, version in releases:
        files = [e for e in manifest.entries
                 if e.get("vehicletype") == vehicle and e.get("format") == "apj"
                 and e.get("mav-firmware-version-type") == f"STABLE-{version}"]
        release = f"{vehicle}-{version}"
        commit = tags.get(release)
        shas = Counter(e["git-sha"] for e in files)
        rows.append({
            "release": release,
            "tag_commit": commit,
            "apj_files": len(files),
            "from_tag_commit": shas.get(commit, 0) if commit else 0,
            "git_sha": dict(shas.most_common()),
            "consistent": bool(files) and commit is not None and set(shas) == {commit},
        })
    return rows


def table(rows: list) -> str:
    """Markdown table: release, tag commit, .apj files and the commits they were built from."""
    out = ["| Release | Tag commit | .apj files | From the tag commit | Other commits | Consistent |",
           "|---|---|---|---|---|---|"]
    for r in rows:
        other = ", ".join(f"`{sha[:8]}` — {n}" for sha, n in r["git_sha"].items() if sha != r["tag_commit"]) or "—"
        tag = f"`{r['tag_commit'][:8]}`" if r["tag_commit"] else "no tag"
        out.append(f"| {r['release']} | {tag} | {r['apj_files']} | {r['from_tag_commit']} | {other} | "
                   f"{'yes' if r['consistent'] else 'no'} |")
    return "\n".join(out) + "\n"
