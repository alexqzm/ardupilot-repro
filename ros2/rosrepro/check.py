"""Этап 1 пилота: все сверки архива по данным rosrepro.collect; итоги — JSON, CSV и README.md.

    python -m rosrepro.check --data <каталог сбора> --out <каталог итогов>
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

from . import __version__, archive, debver


def _base(versions: list[str], codename: str) -> str | None:
    return debver.split_ros(archive.newest(versions), codename)[0]


def run(data: str) -> dict:
    d = archive.load(data)
    meta, distro, codename, arches = d["meta"], d["distro"], d["codename"], d["arches"]
    rel = {ref: archive.released(dist, distro) for ref, dist in d["dists"].items()}
    tags = [t["tag"].split("/", 1)[1] for t in meta["rosdistro"]["tags"]]
    snaps = sorted(n for n, e in meta["snapshots"]["repos"].items() if "error" not in e)
    res: dict = {"tool": f"rosrepro {__version__}", "data": os.path.basename(os.path.normpath(data)),
                 "collected": meta["started"], "run_id": meta["github"].get("GITHUB_RUN_ID"),
                 "distro": distro, "codename": codename, "arches": arches,
                 "rosdistro_head": meta["rosdistro"]["head"], "last_tag": tags[-1]}

    # подписи и ключи
    sig_ok = [e["signature"]["ok"] for e in meta["apt"].values()] + \
             [e["signature"]["ok"] for n, e in meta["snapshots"]["repos"].items() if n in snaps]
    hash_ok = [i.get("hash_ok") for e in list(meta["apt"].values()) +
               [meta["snapshots"]["repos"][n] for n in snaps] for i in e["indexes"].values()]
    res["signatures"] = {"all_ok": all(sig_ok), "count": len(sig_ok), "hashes_all_ok": all(hash_ok),
                         "keys": {k: [{"fingerprint": x["fingerprint"], "expires": x["expires"]} for x in v["keys"]]
                                  for k, v in meta["keys"].items()},
                         "main_date": meta["apt"]["main"]["date"], "testing_date": meta["apt"]["testing"]["date"]}

    # сверка 1: снимок ↔ тег той же даты; основной репозиторий и testing
    table, details = [], []

    def compare(source: str, ref: str) -> None:
        for arch in arches:
            rows, extra = archive.compare(rel[ref], d["indexes"][source][arch], codename)
            c = archive.counts(rows)
            table.append({"source": source, "ref": ref, "arch": arch, "released": len(rows), **c,
                          "extra": len(extra), "match_pct": round(100 * c["match"] / len(rows), 2)})
            details.extend({"source": source, "ref": ref, "arch": arch, "repo": r["repo"], "package": r["package"],
                            "deb": r["deb"], "rosdistro_version": r["version"], "index_version": r["index_version"],
                            "category": r["category"]} for r in rows if r["category"] != "match")
            details.extend({"source": source, "ref": ref, "arch": arch, "repo": "", "package": "", "deb": e["deb"],
                            "rosdistro_version": "", "index_version": ";".join(e["versions"]), "category": "extra"}
                           for e in extra)

    for s in snaps:
        if s in rel:
            compare(f"snapshot:{s}", s)
    compare("main", tags[-1])
    compare("main", "HEAD")
    compare("testing", "HEAD")
    res["compare"], res["details"] = table, details
    snap_rows = [t for t in table if t["source"].startswith("snapshot:")]
    res["snapshot_vs_tag"] = {
        "match_pct_min": min(t["match_pct"] for t in snap_rows), "match_pct_max": max(t["match_pct"] for t in snap_rows),
        "snapshots_with_older_or_newer": sorted({t["ref"] for t in snap_rows if t["older"] or t["newer"]}),
        "snapshots_with_extra": sorted({t["ref"] for t in snap_rows if t["extra"]}),
        "absent_min": min(t["absent"] for t in snap_rows), "absent_max": max(t["absent"] for t in snap_rows)}

    # сверка 2: покрытие тегов снимками
    res["coverage"] = archive.coverage(tags, snaps)

    # сверка 3: основной репозиторий ↔ последний снимок, файл в файл
    ident = {}
    for arch in arches:
        def triples(src):
            return {(n, x["version"], x["sha256"]) for n, rs in d["indexes"][src][arch].items() for x in rs}
        a, b = triples("main"), triples(f"snapshot:{snaps[-1]}")
        ident[arch] = {"main": len(a), "snapshot": len(b), "only_main": len(a - b), "only_snapshot": len(b - a)}
    res["main_vs_last_snapshot"] = {"snapshot": snaps[-1], **ident}

    # сверка 4: одна версия — один файл; сборки одной версии rosdistro
    vf = archive.version_files(d["indexes"])
    res["version_files"] = {"triples": len(vf), "with_several_files": sum(r["n_files"] > 1 for r in vf),
                            "examples": [r for r in vf if r["n_files"] > 1][:20]}
    sb = archive.source_builds(d["indexes"], codename)
    dist: dict = {}
    for r in sb:
        dist[r["n_builds"]] = dist.get(r["n_builds"], 0) + 1
    top = max(sb, key=lambda r: r["n_builds"]) if sb else None
    res["source_builds"] = {"triples": len(sb), "single_build": dist.get(1, 0),
                            "several_builds": len(sb) - dist.get(1, 0), "max_builds": top["n_builds"] if top else 0,
                            "max_examples": sorted({(r["deb"], r["base"]) for r in sb if top and r["n_builds"] == top["n_builds"]}),
                            "distribution": dict(sorted(dist.items()))}
    rebuilds = []
    for a, b in zip(snaps, snaps[1:]):
        for arch in arches:
            A, B = d["indexes"][f"snapshot:{a}"][arch], d["indexes"][f"snapshot:{b}"][arch]
            same = rebuilt = 0
            for deb in set(A) & set(B):
                va = archive.newest([x["version"] for x in A[deb]])
                vb = archive.newest([x["version"] for x in B[deb]])
                if debver.split_ros(va, codename)[0] == debver.split_ros(vb, codename)[0]:
                    same += 1
                    rebuilt += va != vb
            rebuilds.append({"from": a, "to": b, "arch": arch, "same_source": same, "rebuilt": rebuilt,
                             "rebuilt_pct": round(100 * rebuilt / same, 1) if same else None})
    res["rebuilds"] = rebuilds

    # сверка 5: одна синхронизация — одни версии на всех архитектурах
    res["arch_divergence"] = {}
    for s in snaps:
        A, B = (d["indexes"][f"snapshot:{s}"][x] for x in arches[:2])
        res["arch_divergence"][s] = sum(_base([x["version"] for x in A[k]], codename) !=
                                        _base([x["version"] for x in B[k]], codename) for k in set(A) & set(B))

    # сверка 6: теги репозиториев выпуска для всех пар «пакет, версия» на HEAD и тегах синхронизаций
    pairs: dict = {}
    for ref in ["HEAD"] + tags:
        for r in rel[ref]:
            pairs.setdefault((r["url"], r["package"], r["version"]), {**r, "refs": []})["refs"].append(ref)
    rt = archive.release_tags(list(pairs.values()), d["release_tags"], codename)
    present: dict = {}
    for src, by_arch in d["indexes"].items():
        for idx in by_arch.values():
            for deb, recs in idx.items():
                for x in recs:
                    present.setdefault((deb, debver.split_ros(x["version"], codename)[0]), set()).add(src)
    missing = []
    for r in rt:
        if r["status"] != "ok":
            srcs = sorted(present.get((r["deb"], r["version"]), ()))
            missing.append({"repo": r["repo"], "package": r["package"], "version": r["version"], "url": r["url"],
                            "status": r["status"], "first_ref": r["refs"][0], "last_ref": r["refs"][-1],
                            "in_archive": bool(srcs), "archive_sources": ";".join(srcs)})
    st: dict = {}
    for r in rt:
        st[r["status"]] = st.get(r["status"], 0) + 1
    res["release_tags"] = {"pairs": len(rt), "status": st,
                           "missing_with_binaries": sum(m["in_archive"] for m in missing),
                           "missing_with_binaries_repos": sorted({m["repo"] for m in missing if m["in_archive"]})}
    res["release_tags_missing"] = missing
    return res


def _pct(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def _csv(path: str, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def readme(res: dict) -> str:
    sig, cov, svt = res["signatures"], res["coverage"], res["snapshot_vs_tag"]
    keys = {k: v[0] for k, v in sig["keys"].items()}
    main_id = res["main_vs_last_snapshot"]
    lines = [
        f"# Этап 1: сверка архива ROS 2 {res['distro'].capitalize()} (данные {res['collected'][:10]})", "",
        f"Данные: прогон ros2-collect {res['run_id']}, ветка `ros2-data`, каталог `{res['distro']}/{res['data']}`; "
        f"собраны {res['collected']}. rosdistro: HEAD `{res['rosdistro_head'][:12]}`, последний тег "
        f"`{res['distro']}/{res['last_tag']}`. Итоги посчитаны `python -m rosrepro.check` ({res['tool']}).", "",
        f"Подписи InRelease: проверено {sig['count']}, все верны — {'да' if sig['all_ok'] else 'НЕТ'}; хеши Packages.gz "
        f"совпали с InRelease — {'да' if sig['hashes_all_ok'] else 'НЕТ'}. Ключ основного репозитория "
        f"`{keys['ros']['fingerprint']}` действует до {keys['ros']['expires'][:10]}, ключ снимков "
        f"`{keys['snapshots']['fingerprint']}` — до {keys['snapshots']['expires'][:10]}.", "",
        "## Итоги", "",
        f"- Синхронизаций (тегов rosdistro): {cov['tags']}, снимков: {cov['snapshots']}; без снимка — "
        f"{len(cov['tag_only'])}: {', '.join(cov['tag_only']) or 'нет'}; снимков без тега — {len(cov['snapshot_only'])}.",
        f"- Снимок ↔ тег той же даты: совпадает {_pct(svt['match_pct_min'])}–{_pct(svt['match_pct_max'])} % выпущенных "
        f"пакетов; нет в снимке — {svt['absent_min']}–{svt['absent_max']} пакетов; версия старее или новее тега — в снимках "
        f"{', '.join(svt['snapshots_with_older_or_newer']) or 'нет'}; пакеты снимка, которых нет в rosdistro на теге, — в "
        f"{len(svt['snapshots_with_extra'])} снимках.",
        f"- Разные версии на {' и '.join(res['arches'])} в одном снимке: "
        + (", ".join(f"{s} — {n}" for s, n in res["arch_divergence"].items() if n) or "нет") + ".",
        f"- Основной репозиторий ↔ снимок {main_id['snapshot']} (файл в файл, по версии и SHA-256): "
        + "; ".join(f"{a}: {v['main']} и {v['snapshot']} пакетов, только в основном {v['only_main']}, только в снимке "
                    f"{v['only_snapshot']}" for a, v in main_id.items() if a != "snapshot") + ".",
        f"- Одна версия — один файл: троек «пакет, версия, архитектура» {res['version_files']['triples']}, "
        f"с несколькими файлами — {res['version_files']['with_several_files']}.",
        f"- Сборки одной версии rosdistro: троек «пакет, версия rosdistro, архитектура» {res['source_builds']['triples']}, "
        f"собраны больше одного раза — {res['source_builds']['several_builds']}, наибольшее число сборок — "
        f"{res['source_builds']['max_builds']}.",
        f"- Теги выпуска: пар «пакет, версия» {res['release_tags']['pairs']}; "
        + ", ".join(f"{k} — {v}" for k, v in sorted(res["release_tags"]["status"].items()))
        + f"; без тега, но с двоичными пакетами в архиве — {res['release_tags']['missing_with_binaries']} "
        f"({', '.join(res['release_tags']['missing_with_binaries_repos']) or 'нет'}).", "",
        "## Снимок, основной репозиторий и testing ↔ rosdistro", "",
        "| Источник | Сверка с | Арх. | Выпущено | Совпадает | % | Старее | Новее | Нет | Лишние |",
        "|---|---|---|---|---|---|---|---|---|---|"]
    for t in res["compare"]:
        lines.append(f"| {t['source']} | {t['ref']} | {t['arch']} | {t['released']} | {t['match']} | {_pct(t['match_pct'])} "
                     f"| {t['older']} | {t['newer']} | {t['absent']} | {t['extra']} |")
    lines += ["", "«Лишние» — пакеты источника, которых нет в rosdistro на этой ссылке. Строки с расхождениями — "
              "`mismatches.csv`.", "", "## Пересборки без изменения версии rosdistro", "",
              "| С снимка | По снимок | Арх. | Версия rosdistro та же | Пакет пересобран | % |", "|---|---|---|---|---|---|"]
    for r in res["rebuilds"]:
        lines.append(f"| {r['from']} | {r['to']} | {r['arch']} | {r['same_source']} | {r['rebuilt']} | "
                     f"{_pct(r['rebuilt_pct']) if r['rebuilt_pct'] is not None else '—'} |")
    lines += ["", "Пакеты без тега выпуска — `release_tags_missing.csv`.", ""]
    return "\n".join(lines)


def write(res: dict, out: str) -> None:
    os.makedirs(out, exist_ok=True)
    summary = {k: v for k, v in res.items() if k not in ("details", "release_tags_missing")}
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    _csv(os.path.join(out, "compare.csv"), res["compare"])
    _csv(os.path.join(out, "mismatches.csv"), res["details"])
    _csv(os.path.join(out, "rebuilds.csv"), res["rebuilds"])
    _csv(os.path.join(out, "release_tags_missing.csv"), res["release_tags_missing"])
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(res))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m rosrepro.check", description=__doc__.splitlines()[0])
    ap.add_argument("--data", required=True, help="каталог, записанный rosrepro.collect")
    ap.add_argument("--out", required=True, help="каталог итогов")
    a = ap.parse_args(argv)
    write(run(a.data), a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
