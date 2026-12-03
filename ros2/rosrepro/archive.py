"""Сверка архива ROS 2 с метаданными выпуска (пилот, этап 1; данные — rosrepro.collect).

Сверки (см. ros2/README.md):
  compare        — индекс apt (снимок, основной репозиторий, testing) ↔ версии rosdistro на теге;
  coverage       — теги синхронизаций ↔ снимки;
  version_files  — одна версия пакета ↔ сколько разных файлов .deb под ней встречается;
  source_builds  — одна версия rosdistro ↔ сколько разных версий .deb (сборок) из неё сделано;
  release_tags   — пары «пакет, версия» ↔ теги release/... и debian/... в репозиториях выпуска.
"""

from __future__ import annotations

import functools
import gzip
import json
import os
from collections import defaultdict

import yaml

from . import apt, debver

CATEGORIES = ("match", "older", "newer", "absent", "unparsed")


def deb_name(distro: str, package: str) -> str:
    """Имя пакета Debian, которое ферма ROS даёт пакету rosdistro."""
    return f"ros-{distro}-{package.replace('_', '-').lower()}"


def load_dist(path: str) -> dict:
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        return yaml.safe_load(f)


def released(dist: dict, distro: str) -> list[dict]:
    """Выпущенные пакеты distribution.yaml: репозиторий, пакет, версия, адрес и тег выпуска, имя deb."""
    out = []
    for repo, entry in sorted((dist.get("repositories") or {}).items()):
        rel = entry.get("release") or {}
        version = rel.get("version")
        if not version:
            continue
        template = (rel.get("tags") or {}).get("release", f"release/{distro}/{{package}}/{{version}}")
        for package in rel.get("packages") or [repo]:
            out.append({"repo": repo, "package": package, "version": str(version), "url": rel.get("url"),
                        "release_tag": template.format(package=package, version=version,
                                                       upstream_version=str(version).rsplit("-", 1)[0]),
                        "deb": deb_name(distro, package), "status": entry.get("status")})
    return out


def index(stanzas: list[dict], distro: str) -> tuple[dict, int]:
    """{имя deb: [записи]} для ros-<distro>-* без пакетов отладочных символов; и их число."""
    prefix = f"ros-{distro}-"
    out: dict = defaultdict(list)
    dbgsym = 0
    for s in stanzas:
        name = s.get("Package", "")
        if not name.startswith(prefix):
            continue
        if name.endswith("-dbgsym"):
            dbgsym += 1
            continue
        out[name].append({"version": s.get("Version"), "sha256": s.get("SHA256"), "size": s.get("Size"),
                          "filename": s.get("Filename"), "arch": s.get("Architecture")})
    return dict(out), dbgsym


def newest(versions: list[str]) -> str:
    return max(versions, key=functools.cmp_to_key(debver.compare))


def compare(rel: list[dict], idx: dict, codename: str) -> tuple[list[dict], list[dict]]:
    """Каждый выпущенный пакет ↔ его версия в индексе; плюс пакеты индекса, которых нет в rosdistro."""
    rows, seen = [], set()
    for r in rel:
        recs = idx.get(r["deb"], [])
        seen.add(r["deb"])
        version = base = stamp = None
        if not recs:
            cat = "absent"
        else:
            version = newest([x["version"] for x in recs])
            base, stamp = debver.split_ros(version, codename)
            if base is None:
                cat = "unparsed"
            else:
                c = debver.compare(base, r["version"])
                cat = "match" if c == 0 else ("older" if c < 0 else "newer")
        rows.append({**r, "index_version": version, "index_base": base, "stamp": stamp,
                     "n_versions": len(recs), "category": cat})
    extra = [{"deb": name, "versions": sorted(x["version"] for x in recs)}
             for name, recs in sorted(idx.items()) if name not in seen]
    return rows, extra


def counts(rows: list[dict]) -> dict:
    c = {k: 0 for k in CATEGORIES}
    for r in rows:
        c[r["category"]] += 1
    return c


def coverage(tag_dates: list[str], snapshot_names: list[str]) -> dict:
    tags, snaps = set(tag_dates), {n for n in snapshot_names if n != "final"}
    return {"tags": len(tags), "snapshots": len(snaps), "both": sorted(tags & snaps),
            "tag_only": sorted(tags - snaps), "snapshot_only": sorted(snaps - tags)}


def version_files(indexes: dict) -> list[dict]:
    """indexes: {источник: {arch: индекс}}. Для каждой тройки (deb, версия, arch) — файлы и где они лежат."""
    acc: dict = defaultdict(lambda: defaultdict(set))
    for src, by_arch in indexes.items():
        for arch, idx in by_arch.items():
            for deb, recs in idx.items():
                for x in recs:
                    acc[(deb, x["version"], arch)][x["sha256"]].add(src)
    return [{"deb": deb, "version": ver, "arch": arch, "n_files": len(shas),
             "files": {sha: sorted(srcs) for sha, srcs in sorted(shas.items())}}
            for (deb, ver, arch), shas in sorted(acc.items())]


def source_builds(indexes: dict, codename: str) -> list[dict]:
    """Для каждой тройки (deb, версия rosdistro, arch) — какие версии .deb (отметки времени) из неё собраны."""
    acc: dict = defaultdict(lambda: defaultdict(set))
    for src, by_arch in indexes.items():
        for arch, idx in by_arch.items():
            for deb, recs in idx.items():
                for x in recs:
                    base, _ = debver.split_ros(x["version"], codename)
                    if base is not None:
                        acc[(deb, base, arch)][x["version"]].add(src)
    return [{"deb": deb, "base": base, "arch": arch, "n_builds": len(vers),
             "builds": {v: sorted(s) for v, s in sorted(vers.items())}}
            for (deb, base, arch), vers in sorted(acc.items())]


def release_tags(pairs: list[dict], ls_remote: dict, codename: str) -> list[dict]:
    """Пары «пакет, версия» ↔ теги репозитория выпуска (данные git ls-remote из release-tags.json)."""
    rows = []
    for r in pairs:
        repo = ls_remote.get(r["url"])
        if repo is None:
            status = "not_queried"
            has_release = has_debian = None
        elif not repo["ok"]:
            status = "repo_unavailable"
            has_release = has_debian = None
        else:
            refs = repo["refs"]
            has_release = f"refs/tags/{r['release_tag']}" in refs
            has_debian = f"refs/tags/debian/{r['deb']}_{r['version']}_{codename}" in refs
            status = "ok" if has_release and has_debian else (
                "no_release_tag" if not has_release else "no_debian_tag")
        rows.append({**r, "has_release_tag": has_release, "has_debian_tag": has_debian, "status": status})
    return rows


def load(data: str) -> dict:
    """Данные сборщика: meta, distribution.yaml по ссылкам, индексы по источникам и архитектурам."""
    with open(os.path.join(data, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    distro, codename, arches = meta["distro"], meta["codename"], meta["arches"]
    dists = {ref: load_dist(os.path.join(data, info["path"])) for ref, info in meta["rosdistro"]["files"].items()}
    sources = {}
    for name, e in (meta.get("apt") or {}).items():
        sources[name] = os.path.join(data, "apt", name)
    for name, e in ((meta.get("snapshots") or {}).get("repos") or {}).items():
        if "error" not in e:
            sources[f"snapshot:{name}"] = os.path.join(data, "snapshots", name)
    indexes, dbgsym = {}, {}
    for src, path in sources.items():
        indexes[src], dbgsym[src] = {}, {}
        for arch in arches:
            p = os.path.join(path, f"binary-{arch}", "Packages.gz")
            if os.path.exists(p):
                indexes[src][arch], dbgsym[src][arch] = index(apt.read_packages(p), distro)
    ls = {}
    p = os.path.join(data, "release-tags.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            ls = json.load(f)
    return {"meta": meta, "distro": distro, "codename": codename, "arches": arches,
            "dists": dists, "indexes": indexes, "dbgsym": dbgsym, "release_tags": ls}
