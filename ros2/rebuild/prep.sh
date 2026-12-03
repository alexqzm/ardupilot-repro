#!/usr/bin/env bash
# Подготовка исходников в контейнере (аналог задания binarypkg_create_task фермы ROS).
# Ферма: get_sourcedeb.py (пакет исходников из building), append_build_timestamp.py (debchange с
# текущим временем), create_binarydeb_task_generator.py (Build-Depends из .dsc). Здесь: пакет
# исходников той же версии из building, а если его там уже нет — заново из тега debian/... репозитория
# выпуска (как задание sourcedeb: gbp buildpackage -S); вместо debchange в debian/changelog
# дописывается та же запись, что в официальном пакете (версия с отметкой времени и дата).
# Окружение: /io/env (переменные), /io/entry.txt (запись changelog), /tmp/binarydeb — каталог сборки.
set -euxo pipefail
. /io/env
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8

echo "APT::Snapshot \"$UBUNTU_SNAPSHOT\";" > /etc/apt/apt.conf.d/50snapshot
echo 'Acquire::Retries "8";' > /etc/apt/apt.conf.d/80retries
# snapshot.ubuntu.com — только HTTPS, а в базовом образе нет ca-certificates: apt берёт корневые
# сертификаты хоста (смонтированы в /host-ca.crt), чтобы не ставить пакеты не из снимка
echo 'Acquire::https::CaInfo "/host-ca.crt";' > /etc/apt/apt.conf.d/81host-ca
apt-get update -q
apt-get install -q -y gnupg ca-certificates devscripts dpkg-dev python3 git git-buildpackage curl
install -d /etc/apt/keyrings
install -m 644 /rebuild/keys/ros.gpg /etc/apt/keyrings/ros.gpg
echo "deb-src [signed-by=/etc/apt/keyrings/ros.gpg] $BUILDING_URL $CODENAME main" > /etc/apt/sources.list.d/building-src.list
apt-get update -q

cd /tmp/binarydeb
if apt-get source --download-only --only-source "$DEB=$SRCVER"; then
    echo building > /io/source_from
else
    # пакета исходников этой версии в building уже нет: собрать его заново, как задание sourcedeb фермы
    echo gbp > /io/source_from
    TAG="debian/${DEB}_${ROSVER}_${CODENAME}"
    git clone --branch "$TAG" --depth 1 --no-single-branch "$RELEASE_URL" /tmp/sources
    cd /tmp/sources
    git config user.email rebuild@localhost
    git config user.name rebuild
    extra=()
    tree=$(git config --file debian/gbp.conf git-buildpackage.upstream-tree || true)
    if [ "$tree" != tag ]; then
        extra+=("--git-upstream-tag=$(git config --file debian/gbp.conf git-buildpackage.upstream-branch)" --git-upstream-tree=tag)
    fi
    gbp buildpackage --git-ignore-new --git-ignore-branch -S -d -ui -us -uc \
        --lintian-opts --suppress-tags newer-standards-version "${extra[@]}"
    cp /tmp/"${DEB}_${SRCVER}".dsc /tmp/"${DEB}_"*.tar.* /tmp/binarydeb/
    cd /tmp/binarydeb
fi

DSC="${DEB}_${SRCVER}.dsc"
cp "$DSC" /io/
sha256sum "${DEB}_"* > /io/source.sha256
dpkg-source -x "$DSC"
SRCDIR=$(find . -mindepth 1 -maxdepth 1 -type d -name "${DEB}-*" -printf '%f\n')
test "$(echo "$SRCDIR" | wc -l)" = 1
echo "$SRCDIR" > /io/srcdir

# запись changelog с отметкой времени — как в официальном пакете
{ cat /io/entry.txt; echo; cat "$SRCDIR/debian/changelog"; } > /tmp/changelog
mv /tmp/changelog "$SRCDIR/debian/changelog"
test "$(cd "$SRCDIR" && dpkg-parsechangelog -S Version)" = "$VER"

# зависимости сборки, как у фермы: профиль nocheck (в конфигурации run_package_tests: false)
python3 /rebuild/builddeps.py "$DSC" nocheck > /io/builddeps.txt
grep -c "" /io/builddeps.txt
chown -R "$BUILD_UID:$BUILD_UID" /tmp/binarydeb
