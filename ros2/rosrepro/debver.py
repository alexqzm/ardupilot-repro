"""Сравнение версий Debian по алгоритму dpkg (lib/dpkg/version.c: verrevcmp)."""

from __future__ import annotations

import re

_DIGITS = "0123456789"
_LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _order(c: str) -> int:
    if not c or c in _DIGITS:
        return 0
    if c in _LETTERS:
        return ord(c)
    if c == "~":
        return -1
    return ord(c) + 256


def _verrevcmp(a: str, b: str) -> int:
    i = j = 0
    la, lb = len(a), len(b)
    while i < la or j < lb:
        first_diff = 0
        while (i < la and a[i] not in _DIGITS) or (j < lb and b[j] not in _DIGITS):
            ac = _order(a[i] if i < la else "")
            bc = _order(b[j] if j < lb else "")
            if ac != bc:
                return ac - bc
            i += 1
            j += 1
        while i < la and a[i] == "0":
            i += 1
        while j < lb and b[j] == "0":
            j += 1
        while i < la and j < lb and a[i] in _DIGITS and b[j] in _DIGITS:
            if not first_diff:
                first_diff = ord(a[i]) - ord(b[j])
            i += 1
            j += 1
        if i < la and a[i] in _DIGITS:
            return 1
        if j < lb and b[j] in _DIGITS:
            return -1
        if first_diff:
            return first_diff
    return 0


def parse(version: str) -> tuple[int, str, str]:
    """(эпоха, версия исходников, ревизия Debian)."""
    epoch = 0
    if ":" in version:
        e, version = version.split(":", 1)
        epoch = int(e)
    upstream, _, revision = version.rpartition("-")
    if not upstream:
        upstream, revision = revision, ""
    return epoch, upstream, revision


def compare(a: str, b: str) -> int:
    """-1, 0 или 1, как dpkg --compare-versions."""
    ea, ua, ra = parse(a)
    eb, ub, rb = parse(b)
    if ea != eb:
        return -1 if ea < eb else 1
    r = _verrevcmp(ua, ub) or _verrevcmp(ra, rb)
    return (r > 0) - (r < 0)


def split_ros(deb_version: str, codename: str) -> tuple[str | None, str | None]:
    """Версия пакета фермы ROS: «<версия rosdistro><кодовое имя>.<ГГГГММДД>.<ЧЧММСС>».

    Возвращает (версию rosdistro, отметку времени) или (None, None), если строка не такого вида.
    """
    m = re.fullmatch(rf"(.+?){re.escape(codename)}\.(\d{{8}}\.\d{{6}})", deb_version)
    return (m.group(1), m.group(2)) if m else (None, None)
