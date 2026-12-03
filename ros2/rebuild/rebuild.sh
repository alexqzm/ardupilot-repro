#!/usr/bin/env bash
# Пересборка одного официального пакета фермы ROS 2 и сравнение с ним (пилот, этап 2).
#   rebuild.sh <цель.json> <каталог результатов>
# Цель — запись из ros2/rebuild/request.json с полями snapshot, distro, codename, arch, repeat.
# Нужны docker, jq, curl, dpkg-deb, python3; diffoscope — для разбора расхождений.
set -euo pipefail
TARGET=$(realpath "$1")
OUT=$(realpath -m "$2")
HERE=$(cd "$(dirname "$0")" && pwd)
# каталог сборки и кэш apt — рядом с $OUT, а не внутри: их файлы принадлежат root и buildfarm
WORK="$OUT.work"
APT_DIR="$OUT.apt"
mkdir -p "$OUT"/{official,io} "$WORK"
j() { jq -r "$1" "$TARGET"; }

DEB=$(j .deb); VER=$(j .version); SNAP=$(j .snapshot); ARCH=$(j .arch)
DISTRO=$(j .distro); CODENAME=$(j .codename); ROSVER=$(j .rosdistro_version); RELEASE_URL=$(j .release_url)
# снимок ROS для окружения: по умолчанию снимок запроса; ros_snapshot в цели — другой снимок с той же
# сборкой пакета (для проверки, что расхождение дал сдвиг зависимостей)
ENV_SNAP=$(j '.ros_snapshot // .snapshot')
ROS_SNAPSHOT_URL="http://snapshots.ros.org/$DISTRO/$ENV_SNAP/ubuntu"
STAMP=${VER##*"$CODENAME".}                 # 20261031.122131 — когда ферма собрала пакет
SRCVER=${VER%."$STAMP"}                     # 2.11.4-1noble — версия пакета исходников
UBUNTU_SNAPSHOT="${STAMP/./T}Z"             # 20261031T122131Z
DAY=${STAMP%%.*}

# 1. Официальный пакет из снимка, хеш — из индекса снимка (подпись индекса проверена на этапе 1)
fetch() {   # $1 — путь в пуле, $2 — ожидаемый SHA-256, $3 — файл
    curl -fsSL --retry 5 -o "$3" "$ROS_SNAPSHOT_URL/$1"
    echo "$2  $3" | sha256sum -c -
}
fetch "$(j .filename)" "$(j .sha256)" "$OUT/official/$(basename "$(j .filename)")"
if [ "$(j '.dbgsym // empty')" ]; then
    fetch "$(j .dbgsym.filename)" "$(j .dbgsym.sha256)" "$OUT/official/$(basename "$(j .dbgsym.filename)")"
fi

# 2. Запись changelog с отметкой времени из официального пакета (её дописал append_build_timestamp.py)
OFFICIAL_DEB="$OUT/official/$(basename "$(j .filename)")"
if dpkg-deb --fsys-tarfile "$OFFICIAL_DEB" | tar -xO "./usr/share/doc/$DEB/changelog.Debian.gz" 2>/dev/null \
        | gunzip > "$OUT/io/official-changelog" && [ -s "$OUT/io/official-changelog" ]; then
    awk '{print} /^ -- /{exit}' "$OUT/io/official-changelog" > "$OUT/io/entry.txt"
    echo official > "$OUT/io/entry_from"
else
    echo "нет changelog.Debian.gz в официальном пакете" >&2
    echo missing > "$OUT/io/entry_from"
    exit 3
fi
head -1 "$OUT/io/entry.txt" | grep -F "($VER)"

# 3. Базовый образ: последний датированный ubuntu:<codename>-ГГГГММДД не позже дня сборки
IMG_TAG=$(curl -fsSL "https://hub.docker.com/v2/repositories/library/ubuntu/tags?page_size=100&name=$CODENAME-20" \
    | jq -r '.results[].name' | grep -E "^$CODENAME-[0-9]{8}\$" | sort | awk -v d="$CODENAME-$DAY" '$0 <= d' | tail -1 || true)
IMG="ubuntu:${IMG_TAG:-$CODENAME}"
docker pull -q "$IMG"
IMG_DIGEST=$(docker image inspect --format '{{index .RepoDigests 0}}' "$IMG")

BUILD_UID=1000          # uid пользователя buildfarm; у фермы — uid агента Jenkins
BUILD_TZ=UTC+00         # ros_buildfarm/templates/__init__.py: '%s%+03d' % (tzname, timezone) на хосте UTC
cat > "$OUT/io/env" <<EOF
DEB='$DEB'
VER='$VER'
SRCVER='$SRCVER'
ROSVER='$ROSVER'
RELEASE_URL='$RELEASE_URL'
CODENAME='$CODENAME'
UBUNTU_SNAPSHOT='$UBUNTU_SNAPSHOT'
ROS_SNAPSHOT_URL='$ROS_SNAPSHOT_URL'
BUILDING_URL='http://repo.ros2.org/ubuntu/building'
BUILD_UID='$BUILD_UID'
BUILD_TZ='$BUILD_TZ'
REPEAT='$(j 'if .repeat then 1 else 0 end')'
EOF
cp "$TARGET" "$OUT/io/target.json"

mkdir -p "$APT_DIR/lists" "$APT_DIR/archives/partial"
run() {   # $1 — сценарий в контейнере, $2 — журнал, $3 — фаза
    docker run --rm --network=host -e PHASE="${3:-}" \
        -v "$HERE:/rebuild:ro" -v "$OUT/io:/io" -v "$WORK:/tmp/binarydeb" \
        -v /etc/ssl/certs/ca-certificates.crt:/host-ca.crt:ro \
        -v "$APT_DIR/lists:/var/lib/apt/lists" -v "$APT_DIR/archives:/var/cache/apt/archives" \
        "$IMG" bash "/rebuild/$1" 2>&1 | tee "$OUT/$2"
}
status=ok
t0=$(date +%s)
# подготовка — со своим кэшем apt: её пакеты из текущего архива не должны попасть в кэш сборки
docker run --rm --network=host -v "$HERE:/rebuild:ro" -v "$OUT/io:/io" -v "$WORK:/tmp/binarydeb" \
    "$IMG" bash /rebuild/prep.sh 2>&1 | tee "$OUT/prep.log" || status=prep_failed
t1=$(date +%s)
if [ "$status" = ok ]; then
    run build.sh uris.log uris && python3 "$HERE/prefetch.py" "$OUT/io/uris.txt" "$APT_DIR/archives" 12 \
        | tee "$OUT/prefetch.log" || status=env_failed
fi
t2=$(date +%s)
if [ "$status" = ok ]; then run build.sh build.log build || status=build_failed; fi
t3=$(date +%s)
echo $((t2 - t1)) > "$OUT/io/env_seconds"

python3 "$HERE/result.py" "$OUT" --status "$status" --image "$IMG" --image-digest "$IMG_DIGEST" \
    --ubuntu-snapshot "$UBUNTU_SNAPSHOT" --prep-seconds $((t1 - t0)) --build-seconds $((t3 - t2))
