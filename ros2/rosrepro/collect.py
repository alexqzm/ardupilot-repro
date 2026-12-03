"""Сбор данных для сверки архива ROS 2 с метаданными выпуска (пилот, этап 1).

Нужна сеть, поэтому сборщик запускается в GitHub Actions (workflow ros2-collect). Он ничего не
сравнивает, только скачивает, проверяет подписи и хеши и складывает в каталог --out:

  meta.json                                 время сбора, адреса, хеши, проверка подписей
  keys/ros.key                              ключ основного репозитория (ros.key из rosdistro на HEAD)
  keys/ros-snapshots.gpg                    ключ снимков (keyserver.ubuntu.com, отпечаток сверяется)
  rosdistro/<distro>/<ref>.yaml.gz          distribution.yaml на HEAD и на каждом теге <distro>/<дата>
  apt/<main|testing>/InRelease              индексы packages.ros.org
  apt/<main|testing>/binary-<arch>/Packages.gz
  snapshots/<дата>/InRelease                снимки snapshots.ros.org/<distro>
  snapshots/<дата>/binary-<arch>/Packages.gz
  release-tags.json                         git ls-remote репозиториев выпуска:
                                            теги release/<distro>/* и debian/ros-<distro>-*
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import gzip
import hashlib
import http.client
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import yaml

from . import __version__, apt

ROSDISTRO_URL = "https://github.com/ros/rosdistro"
APT_REPOS = {
    "main": "http://packages.ros.org/ros2/ubuntu",
    "testing": "http://packages.ros.org/ros2-testing/ubuntu",
}
SNAPSHOTS = "http://snapshots.ros.org"
# Отпечаток ключа снимков из документации ROS 2 (Installation/Snapshot-Repository)
SNAPSHOT_KEY_FPR = "4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA"
SNAPSHOT_KEY_URL = f"https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x{SNAPSHOT_KEY_FPR}"
USER_AGENT = f"rosrepro/{__version__} (+https://github.com/alexqzm/ardupilot-repro)"


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str, tries: int = 4, timeout: int = 120) -> tuple[bytes, dict]:
    """GET с повторами при сетевых сбоях; 404 не повторяется. Возвращает тело и сведения об ответе."""
    last: Exception | None = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                return body, {"url": url, "final_url": r.geturl(), "status": r.status,
                              "last_modified": r.headers.get("Last-Modified"), "fetched": utcnow(),
                              "size": len(body), "sha256": sha256(body)}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            last = e
        except (OSError, http.client.HTTPException) as e:     # URLError, тайм-аут, обрыв соединения
            last = e
        time.sleep(2 ** attempt)
    raise RuntimeError(f"{url}: {last}")


def write(path: str, data: bytes) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def run(cmd: list[str], **kw) -> bytes:
    return subprocess.run(cmd, check=True, capture_output=True, **kw).stdout


def gpg_env(home: str) -> dict:
    return {**os.environ, "GNUPGHOME": home, "LC_ALL": "C"}


def key_info(path: str, home: str) -> list[dict]:
    """Ключи файла: отпечаток основного ключа, срок действия (UTC), идентификатор пользователя."""
    out = run(["gpg", "--batch", "--show-keys", "--with-colons", path], env=gpg_env(home)).decode()
    keys, cur = [], None
    for ln in out.splitlines():
        f = ln.split(":")
        if f[0] == "pub":
            cur = {"fingerprint": None, "expires": None, "uids": []}
            if f[6]:
                cur["expires"] = dt.datetime.fromtimestamp(int(f[6]), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            keys.append(cur)
        elif f[0] == "fpr" and cur is not None and cur["fingerprint"] is None:
            cur["fingerprint"] = f[9]
        elif f[0] == "uid" and cur is not None:
            cur["uids"].append(f[9])
    return keys


def gpgv(path: str, keyring: str, home: str) -> dict:
    """Проверка подписи InRelease; сохраняются строки состояния gpgv (VALIDSIG, EXPKEYSIG и т. п.)."""
    p = subprocess.run(["gpgv", "--status-fd", "1", "--keyring", keyring, path],
                       capture_output=True, text=True, env=gpg_env(home))
    status = [ln[len("[GNUPG:] "):] for ln in p.stdout.splitlines() if ln.startswith("[GNUPG:] ")]
    validsig = [s.split()[1] for s in status if s.startswith("VALIDSIG ")]
    return {"ok": p.returncode == 0 and bool(validsig), "returncode": p.returncode,
            "validsig": validsig, "status": status, "stderr": p.stderr.strip().splitlines()[-5:]}


def collect_repo(base: str, codename: str, arches: list[str], keyring: str | None, out_dir: str,
                 home: str) -> dict:
    """InRelease и Packages.gz одного репозитория (основного, testing или снимка)."""
    body, info = fetch(f"{base}/dists/{codename}/InRelease")
    write(os.path.join(out_dir, "InRelease"), body)
    entry: dict = {"base": base, "inrelease": info}
    entry["signature"] = gpgv(os.path.abspath(os.path.join(out_dir, "InRelease")), keyring, home) \
        if keyring else None
    fields = apt.inrelease(body.decode("utf-8"))
    for k in ("Date", "Valid-Until", "Suite", "Codename", "Architectures"):
        entry[k.lower().replace("-", "_")] = fields.get(k)
    entry["indexes"] = {}
    for arch in arches:
        rel = f"main/binary-{arch}/Packages.gz"
        expected = fields["SHA256"].get(rel)
        try:
            data, pinfo = fetch(f"{base}/dists/{codename}/{rel}")
        except urllib.error.HTTPError as e:
            entry["indexes"][arch] = {"error": f"HTTP {e.code}", "expected": expected}
            continue
        write(os.path.join(out_dir, f"binary-{arch}", "Packages.gz"), data)
        pinfo["expected"] = {"size": expected[0], "sha256": expected[1]} if expected else None
        pinfo["hash_ok"] = expected is not None and expected == (len(data), pinfo["sha256"])
        entry["indexes"][arch] = pinfo
    return entry


def collect_rosdistro(distro: str, out: str, tmp: str) -> dict:
    """Клон rosdistro без содержимого файлов; distribution.yaml на HEAD и на тегах синхронизаций."""
    repo = os.path.join(tmp, "rosdistro.git")
    run(["git", "clone", "--quiet", "--bare", "--filter=blob:none", ROSDISTRO_URL, repo])

    def git(*args: str) -> bytes:
        return run(["git", "-C", repo, *args])

    head = git("rev-parse", "HEAD").decode().strip()
    meta: dict = {"url": ROSDISTRO_URL, "head": head,
                  "head_date": git("show", "-s", "--format=%cI", head).decode().strip(), "tags": []}
    fmt = "%(refname:strip=2)\t%(objectname)\t%(objecttype)\t%(*objectname)"
    for ln in git("for-each-ref", "--sort=refname", f"--format={fmt}", f"refs/tags/{distro}/").decode().splitlines():
        name, obj, typ, peeled = ln.split("\t")
        commit = peeled or obj
        meta["tags"].append({"tag": name, "object": obj, "type": typ, "commit": commit,
                             "commit_date": git("show", "-s", "--format=%cI", commit).decode().strip()})
    meta["files"] = {}
    for ref, commit in [("HEAD", head)] + [(t["tag"].split("/", 1)[1], t["commit"]) for t in meta["tags"]]:
        data = git("show", f"{commit}:{distro}/distribution.yaml")
        path = f"rosdistro/{distro}/{ref}.yaml.gz"
        write(os.path.join(out, path), gzip.compress(data, compresslevel=9, mtime=0))
        meta["files"][ref] = {"commit": commit, "path": path, "sha256": sha256(data), "size": len(data)}
    write(os.path.join(out, "keys", "ros.key"), git("show", f"{head}:ros.key"))
    return meta


def release_urls(out: str, distro: str, refs: list[str]) -> list[str]:
    urls = set()
    for ref in refs:
        with gzip.open(os.path.join(out, f"rosdistro/{distro}/{ref}.yaml.gz"), "rt", encoding="utf-8") as f:
            dist = yaml.safe_load(f)
        for repo in dist.get("repositories", {}).values():
            url = (repo.get("release") or {}).get("url")
            if url:
                urls.add(url)
    return sorted(urls)


def ls_remote(url: str, distro: str) -> dict:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "/bin/false", "LC_ALL": "C"}
    patterns = [f"refs/tags/release/{distro}/*", f"refs/tags/debian/ros-{distro}-*"]
    err = ""
    for attempt in range(3):
        try:
            p = subprocess.run(["git", "ls-remote", url, *patterns], capture_output=True, text=True,
                               timeout=120, env=env)
        except subprocess.TimeoutExpired:
            err = "timeout"
        else:
            if p.returncode == 0:
                pairs = (ln.split("\t", 1) for ln in p.stdout.splitlines() if "\t" in ln)
                refs = {ref: sha for sha, ref in pairs}
                return {"ok": True, "refs": refs, "checked": utcnow()}
            err = p.stderr.strip()[-500:]
            if "could not read Username" in err or "not found" in err.lower():
                break          # репозиторий удалён, закрыт или переименован — повтор не поможет
        time.sleep(2 + 3 * attempt)
    return {"ok": False, "error": err, "refs": {}, "checked": utcnow()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m rosrepro.collect", description=__doc__.splitlines()[0])
    ap.add_argument("--distro", default="jazzy")
    ap.add_argument("--codename", default="noble")
    ap.add_argument("--arch", action="append", help="архитектура (можно несколько; по умолчанию amd64 и arm64)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=16, help="параллельных git ls-remote")
    ap.add_argument("--skip-apt", action="store_true", help="не скачивать индексы packages.ros.org")
    ap.add_argument("--skip-snapshots", action="store_true", help="не скачивать снимки")
    ap.add_argument("--skip-tags", action="store_true", help="не опрашивать репозитории выпуска")
    a = ap.parse_args(argv)
    arches = a.arch or ["amd64", "arm64"]
    os.makedirs(a.out, exist_ok=True)
    meta: dict = {"tool": f"rosrepro {__version__}", "started": utcnow(), "distro": a.distro,
                  "codename": a.codename, "arches": arches,
                  "github": {k: os.environ.get(k) for k in ("GITHUB_REPOSITORY", "GITHUB_SHA", "GITHUB_RUN_ID",
                                                            "GITHUB_RUN_ATTEMPT", "RUNNER_OS", "RUNNER_ARCH")}}
    problems: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        home = os.path.join(tmp, "gnupg")
        os.makedirs(home, mode=0o700)

        meta["rosdistro"] = collect_rosdistro(a.distro, a.out, tmp)
        print(f"rosdistro {meta['rosdistro']['head'][:12]}: тегов {a.distro}/* —", len(meta["rosdistro"]["tags"]))
        ros_key = os.path.abspath(os.path.join(a.out, "keys", "ros.key"))
        meta["keys"] = {"ros": {"source": f"{ROSDISTRO_URL}/blob/{meta['rosdistro']['head']}/ros.key",
                                "keys": key_info(ros_key, home)}}

        if not a.skip_apt:
            meta["apt"] = {}
            for name, base in APT_REPOS.items():
                e = collect_repo(base, a.codename, arches, ros_key, os.path.join(a.out, "apt", name), home)
                meta["apt"][name] = e
                print(f"apt {name}: Date {e['date']}, подпись {'верна' if e['signature']['ok'] else 'НЕ ПРОВЕРЕНА'}")
                problems += [f"apt {name}: подпись"] if not e["signature"]["ok"] else []
                problems += [f"apt {name} {arch}: хеш" for arch, i in e["indexes"].items() if not i.get("hash_ok")]

        if not a.skip_snapshots:
            body, info = fetch(f"{SNAPSHOTS}/{a.distro}/")
            write(os.path.join(a.out, "snapshots", "index.html"), body)
            names = sorted(set(re.findall(r'href="(?:[^"]*/)?(\d{4}-\d{2}-\d{2}|final)/"', body.decode("utf-8", "replace"))))
            armored, kinfo = fetch(SNAPSHOT_KEY_URL)
            snap_key = os.path.abspath(os.path.join(a.out, "keys", "ros-snapshots.gpg"))
            write(snap_key, run(["gpg", "--batch", "--dearmor"], input=armored, env=gpg_env(home)))
            keys = key_info(snap_key, home)
            key_ok = any(k["fingerprint"] == SNAPSHOT_KEY_FPR for k in keys)
            meta["keys"]["snapshots"] = {"source": SNAPSHOT_KEY_URL, "fetch": kinfo, "keys": keys,
                                         "expected_fingerprint": SNAPSHOT_KEY_FPR, "fingerprint_ok": key_ok}
            problems += [] if key_ok else ["ключ снимков: отпечаток не совпал"]
            meta["snapshots"] = {"index": info, "names": names, "repos": {}}
            for name in names:
                try:
                    e = collect_repo(f"{SNAPSHOTS}/{a.distro}/{name}/ubuntu", a.codename, arches,
                                     snap_key if key_ok else None, os.path.join(a.out, "snapshots", name), home)
                except (urllib.error.HTTPError, RuntimeError) as exc:
                    e = {"error": str(exc)}
                meta["snapshots"]["repos"][name] = e
                sig = (e.get("signature") or {}).get("ok")
                print(f"снимок {name}: {'ошибка ' + e['error'] if 'error' in e else 'подпись ' + ('верна' if sig else 'НЕ ПРОВЕРЕНА')}")

        if not a.skip_tags:
            refs = ["HEAD"] + [t["tag"].split("/", 1)[1] for t in meta["rosdistro"]["tags"]]
            urls = release_urls(a.out, a.distro, refs)
            with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
                tags = dict(zip(urls, ex.map(lambda u: ls_remote(u, a.distro), urls)))
            with open(os.path.join(a.out, "release-tags.json"), "w", encoding="utf-8") as f:
                json.dump(tags, f, ensure_ascii=False, indent=1, sort_keys=True)
            failed = sum(not t["ok"] for t in tags.values())
            meta["release_tags"] = {"repositories": len(urls), "failed": failed, "file": "release-tags.json"}
            print(f"репозитории выпуска: {len(urls)}, не ответили: {failed}")

    meta["finished"] = utcnow()
    meta["problems"] = problems
    with open(os.path.join(a.out, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    for p in problems:
        print("ВНИМАНИЕ:", p, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
