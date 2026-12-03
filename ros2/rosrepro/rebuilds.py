"""Итоги этапа 2: пересборки пакетов фермы ROS (results.json из ветки ros2-data, см. ros2/rebuild/).

    python -m rosrepro.rebuilds --results <каталог прогона в ros2-data> --out <каталог итогов>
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
        rows.append(r)
    return rows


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


def _pct(x: float) -> str:
    return "—" if x != x else f"{100 * x:.1f}".replace(".", ",")


def readme(rows: list[dict], s: dict, title: str) -> str:
    lo, hi = s["bitwise_wilson95"]
    names = {"bitwise": "побитово", "deb_only": "только пакет", "differs": "не совпал", "failed": "не собран"}
    lines = [f"# Этап 2: пересборка пакетов фермы ROS — {title}", "",
             f"Итоги посчитаны `python -m rosrepro.rebuilds` ({s['tool']}).", "", "## Итоги", "",
             f"- Пакетов: {s['targets']}; " + ", ".join(f"{names[o]} — {s['outcomes'][o]}" for o in OUTCOMES) + ".",
             f"- Доля побитово воспроизводимых: {_pct(s['bitwise_share'])} %, 95-процентный интервал Уилсона "
             f"{_pct(lo)} % … {_pct(hi)} %; среди собранных ({s['built']}) — {_pct(s['bitwise_share_of_built'])} %.",
             "- Две наши сборки: " + ", ".join(f"{k} — {v}" for k, v in sorted(s["determinism"].items(), key=str)) + ".",
             f"- Окружение ROS восстановлено точно (нет пакетов ROS, собранных позже официального): {s['env_exact']} из {s['built']}.",
             "- Исходники: " + ", ".join(f"{k} — {v}" for k, v in sorted(s["source_from"].items(), key=str)) + ".",
             "", "## По слоям", "", "| Слой | Пакетов | Побитово | Только пакет | Не совпал | Не собран |", "|---|---|---|---|---|---|"]
    for k, v in s["by_stratum"].items():
        lines.append(f"| {k} | {v['n']} | {v['bitwise']} | {v['deb_only']} | {v['differs']} | {v['failed']} |")
    lines += ["", "## Пакеты", "", "| Пакет | Слой | Итог | Две сборки | ROS позже | Различаются |", "|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (OUTCOMES.index(r["outcome"]), r["deb"])):
        diff = ", ".join(r["differing_files"][:3]) + (" …" if len(r["differing_files"]) > 3 else "")
        lines.append(f"| {r['deb']} | {r.get('stratum')} | {names[r['outcome']]} | {r['determinism'] or '—'} | "
                     f"{r.get('installed_ros_built_later', '—')} | {diff or '—'} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m rosrepro.rebuilds", description=__doc__.splitlines()[0])
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = load(a.results)
    s = summary(rows)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(rows, s, os.path.basename(os.path.normpath(a.results))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
