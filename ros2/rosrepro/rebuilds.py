"""Итоги этапов 2–3: пересборки пакетов фермы ROS (results.json из ветки ros2-data, см. ros2/rebuild/).

    python -m rosrepro.rebuilds --results <каталог прогона в ros2-data> --out <каталог итогов>
        [--stage 3] [--request <запрос с sampling.population_sizes>] [--causes <классы расхождений, JSON>]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from collections import Counter

from . import __version__

OUTCOMES = ("bitwise", "deb_only", "differs", "failed")


def outcome(r: dict) -> str:
    """bitwise — пакет и его -dbgsym совпали; deb_only — совпал только пакет; differs; failed — не собран."""
    if r.get("status") != "ok" or not r.get("main") or r["main"].get("ours") is None:
        return "failed"
    if not r["main"]["identical"]:
        return "differs"
    if r.get("dbgsym") and not r["dbgsym"]["identical"]:
        return "deb_only"
    return "bitwise"


def determinism(r: dict) -> str | None:
    """Совпали ли две наши сборки; если нет — помогает ли PYTHONHASHSEED=0."""
    rep = r.get("repeat")
    if not rep:
        return None
    if rep["identical_to_run1"]:
        return "deterministic"
    hs = r.get("hashseed")
    if hs and hs["run3_identical_to_run4"]:
        return "hashseed"          # расхождение уходит при закреплённом PYTHONHASHSEED
    return "nondeterministic"


_PATH = re.compile(r"^(?:│ )*[├└]── (\./\S+)")


def differing_files(diffoscope_text: str) -> list[str]:
    """Пути файлов внутри пакета, которые различаются (строки дерева diffoscope вида ├── ./путь)."""
    out = []
    for ln in diffoscope_text.splitlines():
        m = _PATH.match(ln.replace("│ ", "│ "))
        if m and m.group(1) not in ("./md5sums",):
            out.append(m.group(1))
    return sorted(set(out))


def file_class(path: str) -> str:
    if path in ("./control",):
        return "control"
    if re.search(r"\.(so(\.\d+)*|a)$", path) or "/lib/" in path and not re.search(r"\.\w+$", path):
        return "elf"
    if path.endswith(".debug"):
        return "debug"
    if re.search(r"\.(c|cc|cpp|cxx|h|hh|hpp|hxx)$", path):
        return "generated_source"
    if re.search(r"\.(py|pyc)$", path):
        return "python"
    return "other"


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def load(results_dir: str) -> list[dict]:
    rows = []
    for name in sorted(os.listdir(results_dir)):
        p = os.path.join(results_dir, name, "result.json")
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as f:
            r = json.load(f)
        r["outcome"] = outcome(r)
        r["determinism"] = determinism(r)
        files = []
        for rep in ("diffoscope-deb.txt",):
            q = os.path.join(results_dir, name, rep)
            if os.path.isfile(q):
                with open(q, encoding="utf-8", errors="replace") as f:
                    files = differing_files(f.read())
        r["differing_files"] = files
        r["differing_classes"] = sorted({file_class(x) for x in files})
        r["run"] = os.path.basename(os.path.normpath(results_dir))
        rows.append(r)
    return rows


def combine(dirs: list[str]) -> list[dict]:
    """Итог по каждому пакету из нескольких прогонов: первый прогон, где пакет собран (status ok);
    если нигде не собран — последняя попытка. В attempts — все прогоны пакета по порядку."""
    best: dict = {}
    for d in dirs:
        for r in load(d):
            prev = best.get(r["deb"])
            attempts = (prev["attempts"] if prev else []) + [r["run"]]
            if prev is None or (prev["status"] != "ok"):
                r["attempts"] = attempts
                best[r["deb"]] = r
            else:
                prev["attempts"] = attempts
    return [best[k] for k in sorted(best)]


def summary(rows: list[dict]) -> dict:
    n = len(rows)
    oc = Counter(r["outcome"] for r in rows)
    built = [r for r in rows if r["outcome"] != "failed"]
    k = oc["bitwise"]
    res = {"tool": f"rosrepro {__version__}", "targets": n, "outcomes": {o: oc.get(o, 0) for o in OUTCOMES},
           "bitwise_share": k / n if n else math.nan, "bitwise_wilson95": wilson(k, n),
           "built": len(built), "bitwise_share_of_built": k / len(built) if built else math.nan,
           "bitwise_wilson95_of_built": wilson(k, len(built)),
           "determinism": dict(Counter(r["determinism"] for r in built)),
           "env_exact": sum(1 for r in built if r.get("installed_ros_built_later") == 0),
           "source_from": dict(Counter(r.get("source_from") for r in rows)),
           "by_stratum": {}, "differing_classes": dict(Counter(c for r in built for c in r["differing_classes"]))}
    for s in sorted({r.get("stratum") for r in rows}, key=str):
        sub = [r for r in rows if r.get("stratum") == s]
        res["by_stratum"][s] = {"n": len(sub), **{o: sum(r["outcome"] == o for r in sub) for o in OUTCOMES}}
    return res


def deb_identical(r: dict) -> bool:
    """Совпал ли сам пакет (без -dbgsym) — основной показатель этапа 3."""
    return r["outcome"] in ("bitwise", "deb_only")


def stratified(rows: list[dict], population_sizes: dict) -> dict:
    """Стратифицированная оценка доли пакетов, совпавших побитово (без -dbgsym): веса слоёв N_h/N;
    95-процентный интервал — нормальное приближение с поправкой на конечность слоя (1 - n_h/N_h)."""
    total = sum(population_sizes.values())
    est = var = 0.0
    per = {}
    for h, nh_pop in sorted(population_sizes.items()):
        sub = [r for r in rows if r.get("stratum") == h]
        n = len(sub)
        if n == 0:
            continue
        k = sum(deb_identical(r) for r in sub)
        p, w = k / n, nh_pop / total
        est += w * p
        if n > 1:
            var += w * w * (1 - n / nh_pop) * p * (1 - p) / (n - 1)
        per[h] = {"N": nh_pop, "n": n, "k": k, "share": p, "wilson95": wilson(k, n)}
    half = 1.959963984540054 * math.sqrt(var)
    return {"estimate": est, "ci95_normal": (est - half, est + half), "strata": per}


def _pct(x: float) -> str:
    return "—" if x != x else f"{100 * x:.1f}".replace(".", ",")


def readme(rows: list[dict], s: dict, title: str, runs: list[str] = (), confirm: list[dict] = (),
           stage: int = 2) -> str:
    lo, hi = s["bitwise_wilson95"]
    names = {"bitwise": "побитово", "deb_only": "только пакет", "differs": "не совпал", "failed": "не собран"}
    lines = [f"# Этап {stage}: пересборка пакетов фермы ROS — {title}", "",
             f"Итоги посчитаны `python -m rosrepro.rebuilds` ({s['tool']}). Прогоны (ветка `ros2-data`, "
             f"`jazzy-rebuild/`): {', '.join(runs) or title}; итог пакета — из первого прогона, где он собран.",
             "", "## Итоги", "",
             f"- Пакетов: {s['targets']}; " + ", ".join(f"{names[o]} — {s['outcomes'][o]}" for o in OUTCOMES) + ".",
             f"- Доля побитово воспроизводимых: {_pct(s['bitwise_share'])} %, 95-процентный интервал Уилсона "
             f"{_pct(lo)} % … {_pct(hi)} %; среди собранных ({s['built']}) — {_pct(s['bitwise_share_of_built'])} %."]
    if "stratified" in s:
        st = s["stratified"]
        lines.append(f"- Стратифицированная оценка доли совпавших пакетов (веса слоёв N_h/N): {_pct(st['estimate'])} %, "
                     f"95-процентный интервал {_pct(st['ci95_normal'][0])} % … {_pct(st['ci95_normal'][1])} % "
                     "(нормальное приближение с поправкой на конечность слоя).")
    if confirm:
        c = s.get("bitwise_with_corrected_environment")
        if c:
            lines.append(f"- С поправкой окружения (проверочные пересборки ниже): {c['k']} из {c['n']}, "
                         f"{_pct(c['k'] / c['n'])} %, интервал Уилсона {_pct(c['wilson95'][0])} % … {_pct(c['wilson95'][1])} %.")
    lines += ["- Две наши сборки: " + ", ".join(f"{k} — {v}" for k, v in sorted(s["determinism"].items(), key=str)) + ".",
              f"- Окружение ROS восстановлено точно (нет пакетов ROS, собранных позже официального): {s['env_exact']} из {s['built']}.",
              "- Исходники: " + ", ".join(f"{k} — {v}" for k, v in sorted(s["source_from"].items(), key=str)) + ".",
              "", "## По слоям", "", "| Слой | Пакетов | Побитово | Только пакет | Не совпал | Не собран |", "|---|---|---|---|---|---|"]
    for k, v in s["by_stratum"].items():
        lines.append(f"| {k} | {v['n']} | {v['bitwise']} | {v['deb_only']} | {v['differs']} | {v['failed']} |")
    if "stratified" in s:
        lines += ["", "Доли совпавших пакетов по слоям (N_h — размер слоя в совокупности):", "",
                  "| Слой | N_h | n_h | Совпало | Доля | Интервал Уилсона |", "|---|---|---|---|---|---|"]
        for h, v in s["stratified"]["strata"].items():
            lines.append(f"| {h} | {v['N']} | {v['n']} | {v['k']} | {_pct(v['share'])} % | "
                         f"{_pct(v['wilson95'][0])} % … {_pct(v['wilson95'][1])} % |")
    if s.get("hidden_inputs"):
        lines += ["", "## Скрытые входы: классы расхождений", "",
                  "Разметка — файл `causes.json` рядом с этим README; пакеты, совпавшие после поправки окружения, "
                  "отнесены к своему классу.", "",
                  "| Класс | Пакетов | Пакеты | Чем подтверждено |", "|---|---|---|---|"]
        for key, c in s["hidden_inputs"].items():
            pk = ", ".join(p.removeprefix("ros-jazzy-") for p in c["packages"])
            lines.append(f"| {key}: {c['title']} | {len(c['packages'])} | {pk} | {c['evidence']} |")
    lines += ["", "## Пакеты", "", "| Пакет | Слой | Итог | Две сборки | ROS позже | Исходники | Прогон | Различаются |",
              "|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (OUTCOMES.index(r["outcome"]), r["deb"])):
        diff = ", ".join(f"`{x}`" for x in r["differing_files"][:2]) + (" …" if len(r["differing_files"]) > 2 else "")
        lines.append(f"| {r['deb']} | {r.get('stratum')} | {names[r['outcome']]} | {r['determinism'] or '—'} | "
                     f"{r.get('installed_ros_built_later', '—')} | {r.get('source_from') or '—'} | "
                     f"{' → '.join(x.rsplit('-run', 1)[-1] for x in r.get('attempts', [r.get('run', '')]))} | {diff or '—'} |")
    if confirm:
        lines += ["", "## Проверка сдвига зависимостей", "",
                  "| Пакет | Снимок ROS для окружения | ROS позже | Итог | Две сборки |", "|---|---|---|---|---|"]
        for r in confirm:
            lines.append(f"| {r['deb']} | {r.get('ros_snapshot')} | {r.get('installed_ros_built_later', '—')} | "
                         f"{names[r['outcome']]} | {r['determinism'] or '—'} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m rosrepro.rebuilds", description=__doc__.splitlines()[0])
    ap.add_argument("--results", action="append", required=True,
                    help="каталог прогона; можно несколько: основной, затем повторы")
    ap.add_argument("--confirm", action="append", default=[], help="каталог проверочного прогона")
    ap.add_argument("--title", default=None)
    ap.add_argument("--stage", type=int, default=2, help="номер этапа в заголовке README")
    ap.add_argument("--request", default=None,
                    help="запрос с sampling.population_sizes — для стратифицированной оценки и долей по слоям")
    ap.add_argument("--causes", default=None,
                    help="JSON с классами расхождений: {класс: {title, packages, evidence}}; копируется в --out")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = combine(a.results)
    confirm = [r for d in a.confirm for r in load(d)]
    s = summary(rows)
    if a.request:
        with open(a.request, encoding="utf-8") as f:
            s["stratified"] = stratified(rows, json.load(f)["sampling"]["population_sizes"])
    if a.causes:
        with open(a.causes, encoding="utf-8") as f:
            causes = json.load(f)
        known = {r["deb"] for r in rows}
        unknown = sorted(p for c in causes.values() for p in c["packages"] if p not in known)
        if unknown:
            raise SystemExit(f"--causes: пакетов нет среди итогов: {', '.join(unknown)}")
        s["hidden_inputs"] = causes
    s["runs"] = [os.path.basename(os.path.normpath(d)) for d in a.results]
    s["confirm"] = [{k: r.get(k) for k in ("deb", "ros_snapshot", "outcome", "determinism", "installed_ros_built_later")}
                    for r in confirm]
    s["causes"] = {}
    for r in rows:
        if r["outcome"] == "differs":
            if r["determinism"] == "hashseed":
                c = "rosidl: порядок обхода множества (PYTHONHASHSEED)"
            elif (r.get("installed_ros_built_later") or 0) > 0:
                c = "сдвиг зависимостей ROS (снимок окружения)"
            else:
                c = "другое"
            s["causes"].setdefault(c, []).append(r["deb"])
    k = s["outcomes"]["bitwise"] + sum(1 for r in confirm if r["outcome"] == "bitwise")
    s["bitwise_with_corrected_environment"] = {"k": k, "n": s["targets"], "wilson95": wilson(k, s["targets"])}
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(rows, s, a.title or s["runs"][0], s["runs"], confirm, stage=a.stage))
    if a.causes:
        with open(os.path.join(a.out, "causes.json"), "w", encoding="utf-8") as f:
            json.dump(s["hidden_inputs"], f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, "packages.json"), "w", encoding="utf-8") as f:
        json.dump([{k: r.get(k) for k in ("deb", "version", "stratum", "outcome", "determinism", "source_from",
                                          "installed_ros_built_later", "attempts", "differing_files", "image",
                                          "ubuntu_snapshot", "ros_snapshot", "main", "dbgsym", "repeat", "hashseed")}
                   for r in rows], f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
