#!/usr/bin/env bash
# Сборка двоичного пакета в контейнере (аналог задания binarypkg_task фермы ROS, шаблон
# ros_buildfarm/templates/release/deb/binarypkg_task.Dockerfile.em и build_binarydeb.py).
# Порядок установки и окружение — как у фермы: locales, пользователь buildfarm, репозиторий ROS,
# python3, git python3-yaml, dh-python, ccache, RTI_NC_LICENSE_ACCEPTED=yes, затем apt-src и
# Build-Depends без закрепления версий. Отличие: репозиторий ROS — снимок snapshots.ros.org вместо
# building, пакеты Ubuntu — snapshot.ubuntu.com на момент сборки официального пакета.
#   PHASE=uris  — только записать в /io/uris.txt адреса всех пакетов, которые понадобятся
#                 (их параллельно скачивает хост: snapshot.ubuntu.com медленный при одном соединении);
#   PHASE=build — установка (из предзагруженного кэша) и сборка.
# REPEAT=1 — вторая сборка из нетронутой копии исходников без ccache (проверка детерминизма);
#            если она разошлась с первой — ещё две с PYTHONHASHSEED=0.
set -euo pipefail
export PS4='+ $(date -u +%T) '
set -x
. /io/env
export DEBIAN_FRONTEND=noninteractive

# в образе ubuntu есть docker-clean: он удаляет скачанные пакеты после каждого apt-get update/install
# и стёр бы предзагруженный кэш; на содержимое сборки это не влияет
rm -f /etc/apt/apt.conf.d/docker-clean
echo "APT::Snapshot \"$UBUNTU_SNAPSHOT\";" > /etc/apt/apt.conf.d/50snapshot
printf 'Acquire::Retries "8";\nAcquire::http::Timeout "60";\nAcquire::https::Timeout "60";\n' > /etc/apt/apt.conf.d/80retries
# snapshot.ubuntu.com — только HTTPS, а в базовом образе нет ca-certificates: apt берёт корневые
# сертификаты хоста (смонтированы в /host-ca.crt), чтобы не ставить пакеты не из снимка
echo 'Acquire::https::CaInfo "/host-ca.crt";' > /etc/apt/apt.conf.d/81host-ca
# кэш пакетов общий для фаз и предзагружен хостом; ферма чистит его после каждой установки,
# на содержимое сборки это не влияет
echo 'APT::Keep-Downloaded-Packages "true";' > /etc/apt/apt.conf.d/82keep
install -d /etc/apt/keyrings
install -m 644 /rebuild/keys/ros-snapshots.gpg /etc/apt/keyrings/ros-snapshots.gpg
ROS_LIST="deb [signed-by=/etc/apt/keyrings/ros-snapshots.gpg] $ROS_SNAPSHOT_URL $CODENAME main"
FARM_PACKAGES="locales gnupg ca-certificates python3 git python3-yaml dh-python ccache"

if [ "$PHASE" = uris ]; then
    echo "$ROS_LIST" > /etc/apt/sources.list.d/buildfarm.list
    apt-get update -q
    # shellcheck disable=SC2046
    apt-get install -q -y --print-uris $FARM_PACKAGES $(cat /io/builddeps.txt) | grep "^'" > /io/uris.txt
    grep -c "" /io/uris.txt
    exit 0
fi

apt-get update -q && apt-get install -q -y locales
echo "en_US.UTF-8 UTF-8" >> /etc/locale.gen
locale-gen en_US.UTF-8
if id -nu "$BUILD_UID" >/dev/null 2>&1; then userdel -r "$(id -nu "$BUILD_UID")"; fi
useradd -u "$BUILD_UID" -l -m buildfarm
apt-get install -q -y gnupg ca-certificates
echo "$ROS_LIST" > /etc/apt/sources.list.d/buildfarm.list
apt-get update -q && apt-get install -q -y python3
apt-get install -q -y git python3-yaml
apt-get install -q -y dh-python
apt-get install -q -y ccache
# shellcheck disable=SC2046
apt-get install -q -y -o Debug::pkgProblemResolver=yes $(cat /io/builddeps.txt)
dpkg-query -W -f='${binary:Package}\t${Version}\n' | sort > /io/installed.tsv

SRCDIR=$(cat /io/srcdir)
cp -a "/tmp/binarydeb/$SRCDIR" /tmp/pristine

build() {   # $1 — каталог для результатов, $2 — дополнительные переменные окружения
    runuser -u buildfarm -- env -i HOME=/home/buildfarm LANG=en_US.UTF-8 TZ="$BUILD_TZ" \
        PATH="/usr/lib/ccache:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
        RTI_NC_LICENSE_ACCEPTED=yes DEB_BUILD_OPTIONS=nocheck DEB_BUILD_PROFILES=nocheck $2 \
        bash -c "cd /tmp/binarydeb/$SRCDIR && apt-src import $DEB --here --version $VER && dpkg-buildpackage -b -us -uc -Pnocheck"
    mkdir -p "$1"
    mv /tmp/binarydeb/*.deb /tmp/binarydeb/*.ddeb /tmp/binarydeb/*.buildinfo /tmp/binarydeb/*.changes "$1"/ 2>/dev/null || true
}

start=$(date +%s)
build /io/run1 ""
echo $(( $(date +%s) - start )) > /io/build_seconds
if [ "${REPEAT:-0}" = 1 ]; then
    rm -rf "/tmp/binarydeb/$SRCDIR"
    cp -a /tmp/pristine "/tmp/binarydeb/$SRCDIR"
    chown -R "$BUILD_UID:$BUILD_UID" "/tmp/binarydeb/$SRCDIR"
    build /io/run2 "CCACHE_DISABLE=1"
    # если две сборки разошлись — ещё две с закреплённым PYTHONHASHSEED: так видно, виноват ли
    # случайный порядок обхода множеств в генераторах кода на Python
    if ! cmp -s /io/run1/"${DEB}_${VER}"_*.deb /io/run2/"${DEB}_${VER}"_*.deb; then
        for r in run3 run4; do
            rm -rf "/tmp/binarydeb/$SRCDIR"
            cp -a /tmp/pristine "/tmp/binarydeb/$SRCDIR"
            chown -R "$BUILD_UID:$BUILD_UID" "/tmp/binarydeb/$SRCDIR"
            build "/io/$r" "CCACHE_DISABLE=1 PYTHONHASHSEED=0"
        done
    fi
fi
chmod -R a+rwX /io
