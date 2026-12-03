"""Параллельная загрузка пакетов по списку apt-get --print-uris в каталог кэша apt.

snapshot.ubuntu.com отдаёт файлы медленно, а apt качает с одного хоста в одно соединение; здесь —
в несколько потоков, с проверкой хеша из того же списка (apt проверит его ещё раз при установке).

    python3 prefetch.py <uris.txt> <каталог archives> [потоков]
"""

import concurrent.futures as cf
import hashlib
import os
import sys
import time
import urllib.request

ALGO = {"SHA512": "sha512", "SHA256": "sha256", "SHA1": "sha1", "MD5Sum": "md5"}


def fetch(line, dest):
    url, name, size, digest = line.split()
    url = url.strip("'")
    algo, _, expected = digest.partition(":")
    path = os.path.join(dest, name)
    for attempt in range(8):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                data = r.read()
            if len(data) != int(size) or hashlib.new(ALGO[algo], data).hexdigest() != expected:
                raise ValueError(f"хеш или размер не совпали: {name}")
            with open(path + ".part", "wb") as f:
                f.write(data)
            os.replace(path + ".part", path)
            return len(data)
        except Exception as e:      # сетевые сбои снимка — повторяем
            last = e
            time.sleep(min(60, 2 ** attempt))
    raise RuntimeError(f"{url}: {last}")


def main(argv):
    lines = [ln for ln in open(argv[1], encoding="utf-8").read().splitlines() if ln.startswith("'")]
    dest = argv[2]
    workers = int(argv[3]) if len(argv) > 3 else 16
    os.makedirs(dest, exist_ok=True)
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        total = sum(ex.map(lambda ln: fetch(ln, dest), lines))
    print(f"скачано {len(lines)} пакетов, {total / 1e6:.1f} МБ за {time.time() - t0:.0f} с")


if __name__ == "__main__":
    main(sys.argv)
