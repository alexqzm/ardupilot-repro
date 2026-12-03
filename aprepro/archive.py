"""Согласованность архива сервера прошивок с тегами выпусков.

Для стабильного выпуска изделия сравнивает git-sha всех файлов .apj выпуска в манифесте с коммитом
тега <Изделие>-<версия>. Расхождение значит, что архив и тег указывают на разные коммиты: например,
при перевыпуске тег переставили, а прошивки плат не пересобрали (Copter 4.6.3).
"""
from __future__ import annotations

from collections import Counter


def check(manifest, releases: list, tags: dict) -> list:
    """releases — [(изделие, версия)], tags — {"Изделие-версия": коммит}; по строке на выпуск."""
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
    """Таблица Markdown: выпуск, коммит тега, файлы .apj и коммиты, из которых они собраны."""
    out = ["| Выпуск | Коммит тега | Файлов .apj | Из коммита тега | Другие коммиты | Согласован |",
           "|---|---|---|---|---|---|"]
    for r in rows:
        other = ", ".join(f"`{sha[:8]}` — {n}" for sha, n in r["git_sha"].items() if sha != r["tag_commit"]) or "—"
        tag = f"`{r['tag_commit'][:8]}`" if r["tag_commit"] else "тега нет"
        out.append(f"| {r['release']} | {tag} | {r['apj_files']} | {r['from_tag_commit']} | {other} | "
                   f"{'да' if r['consistent'] else 'нет'} |")
    return "\n".join(out) + "\n"
