"""Аттестация пересборки: утверждение in-toto v1 с предикатом пересборки SCII.

Предикат urn:scii:predicate:rebuild:v1 — тот, что гейт scii-gate проверяет у свидетельств s23
(воспроизводимая сборка) и s24 (независимая контрольная пересборка): исходный коммит, SHA-256
тулчейна, кто пересобирал, дайджест пересобранного образа, дайджест проверяемого (кандидата) и
итог MATCH или MISMATCH. Субъекты утверждения — официальные файлы: .apj и образ из него.

С версии 0.1.2 предикат содержит ещё коммит, на который указывает тег выпуска (source.tagCommit),
и версию Python, выполнявшего сборку (environment.python). Без коммита тега итог MATCH для
прошивки, собранной из коммита сервера, читается как подтверждение сборки из тега, хотя тег может
указывать на другой коммит (случай Copter 4.6.3). Поля только добавлены, поэтому тип предиката
прежний.

Подпись утверждения делает тот, кто пересобирал: в CI этого репозитория — бесключевой подписью
Sigstore (actions/attest), если при запуске включена публикация аттестаций.
"""
from __future__ import annotations

import os
from pathlib import Path

from .manifest import VEHICLES
from .util import rjson, wjson

PREDICATE_TYPE = "urn:scii:predicate:rebuild:v1"
STATEMENT_TYPE = "https://in-toto.io/Statement/v1"


def builder_id() -> str:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return (f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ['GITHUB_REPOSITORY']}"
                f"/actions/runs/{os.environ.get('GITHUB_RUN_ID', '?')}")
    return "urn:ardupilot-repro:local"


def statement(result: dict, toolchain: dict, python: str | None = None, builder: str | None = None) -> dict:
    """python — версия интерпретатора, выполнявшего сборку (по умолчанию result["python"]);
    builder — кто пересобирал (по умолчанию определяется по окружению, builder_id())."""
    binary = VEHICLES[result["vehicle"]]["binary"]
    off, reb = result["official"], result["rebuilt"]
    # кандидат — образ внутренней флеш-памяти, а у плат, где прошивка целиком во внешней, — образ extf
    key = "image_sha256" if off["image_size"] else "extf_sha256"
    return {
        "_type": STATEMENT_TYPE,
        "subject": [{"name": f"{result['board']}/{binary}.apj", "digest": {"sha256": off["apj_sha256"]}},
                    {"name": f"{result['board']}/{binary}.bin", "digest": {"sha256": off[key]}}],
        "predicateType": PREDICATE_TYPE,
        "predicate": {
            # commit — из чего собрано; tag и tagCommit — что разработчики назвали выпуском.
            # Расхождение commit и tagCommit проверяющий должен объяснить, а не пропустить.
            "source": {"uri": f"git+https://github.com/ArduPilot/ardupilot@{result['build_commit']}",
                       "commit": result["build_commit"], "tag": result["tag"],
                       "tagCommit": result.get("tag_commit")},
            "toolchain": {"uri": toolchain["url"], "sha256": toolchain["sha256"], "name": toolchain["name"]},
            "builder": {"id": builder or builder_id()},
            # от чего, кроме исходников и тулчейна, зависит результат: версия Python (waf из 4.4
            # несовместим с 3.11), zlib интерпретатора (сжатие ROMFS) и каталоги дерева, сборки и
            # тулчейна (пути в образе: lwIP в 4.5–4.6, отладочная информация у плат с прошивкой
            # во внешней флеш-памяти)
            "environment": {"python": python or result.get("python"), "pythonZlib": result.get("python_zlib"),
                            "srcPath": result.get("src_path"), "outDir": result.get("out_dir"),
                            "toolchainDir": result.get("toolchain_dir")},
            "board": result["board"], "vehicle": result["vehicle"], "version": result["version"],
            "candidate": {"sha256": off[key], "apj_sha256": off["apj_sha256"], "url": result["official_url"]},
            "rebuilt": {"sha256": reb.get(key), "apj_sha256": reb["apj_sha256"]},
            "result": "MATCH" if result["verdict"] in ("reproducible", "image-identical") else "MISMATCH",
            "verdict": result["verdict"],
            "finishedOn": result["finished"],
        },
    }


def regenerate(results) -> list:
    """Перевыпустить аттестации из сохранённых результатов, без пересборки.

    Для каждого <группа>/<плата>.intoto.json берутся результат <плата>.json, версия Python и
    тулчейн из _group.json и идентификатор того, кто пересобирал, из прежней аттестации: данные
    те же, что у запуска, в котором выполнены сборки, меняется только состав полей. Возвращает
    список перезаписанных файлов."""
    done = []
    for old in sorted(Path(results).rglob("*.intoto.json")):
        res = rjson(old.with_name(old.name[:-len(".intoto.json")] + ".json"))
        env = rjson(old.parent / "_group.json")
        prev = rjson(old)
        st = statement(res, env["toolchain"], python=env.get("python"),
                       builder=prev["predicate"]["builder"]["id"])
        wjson(old, st)
        done.append(old)
    return done
