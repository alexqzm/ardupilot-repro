# ardupilot-repro

[![CI](https://github.com/alexqzm/ardupilot-repro/actions/workflows/ci.yml/badge.svg)](https://github.com/alexqzm/ardupilot-repro/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24742169.svg)](https://doi.org/10.5281/zenodo.24742169)

**English:** [README.en.md](README.en.md)

Воспроизводимость официальных прошивок [ArduPilot](https://ardupilot.org): можно ли, имея только
открытый исходный код, получить побитово ту же прошивку, что опубликована на
[firmware.ardupilot.org](https://firmware.ardupilot.org). Инструмент `aprepro` пересобирает
прошивки из коммита выпуска с закреплённым тулчейном, сверяет их с официальными, разбирает
расхождения и выпускает аттестацию пересборки — свидетельство s24 «независимая контрольная
пересборка» для гейта [scii-gate](https://github.com/alexqzm/scii-gate).

Исследование — часть работы над диссертацией «Метод обеспечения целостности цепочки сборки и
обновления программного обеспечения киберфизических систем на основе графа доказательств»:
проверка того, что свидетельства s23 и s24 выполнимы для реальной цепочки выпуска ПО автопилота
БВС, и при каких условиях.

## Результаты

План зафиксирован до прогона: 12 групп «изделие × выпуск» (Copter и Plane 4.4.4, 4.5.7, 4.6.3,
4.7.2; Rover 4.4.0, 4.5.7, 4.6.3, 4.7.2), в каждой 8 плат постоянной панели и 4 случайные платы, плюс
группа сборки из тега — 152 сборки. Полная таблица — [`docs/results.md`](docs/results.md).

<!-- results:begin -->
Официальные прошивки, пересобранные из коммитов выпусков: 144; побитово совпали — 133, совпали только образы — 0, не совпали — 11.
Случайная часть выборки: воспроизводимы 46 из 48, 95-процентный интервал Уилсона 86,0 % … 98,8 %.

| Группа | Собрано из | Побитово | Образ | Не совпало | Ошибка |
|---|---|---|---|---|---|
| Copter-4.4.4 | коммита выпуска | 11 | 0 | 1 | 0 |
| Copter-4.5.7 | коммита выпуска | 11 | 0 | 1 | 0 |
| Copter-4.6.3 | коммита выпуска | 10 | 0 | 2 | 0 |
| Copter-4.7.2 | коммита выпуска | 12 | 0 | 0 | 0 |
| Plane-4.4.4 | коммита выпуска | 11 | 0 | 1 | 0 |
| Plane-4.5.7 | коммита выпуска | 11 | 0 | 1 | 0 |
| Plane-4.6.3 | коммита выпуска | 10 | 0 | 2 | 0 |
| Plane-4.7.2 | коммита выпуска | 12 | 0 | 0 | 0 |
| Rover-4.4.0 | коммита выпуска | 12 | 0 | 0 | 0 |
| Rover-4.5.7 | коммита выпуска | 11 | 0 | 1 | 0 |
| Rover-4.6.3 | коммита выпуска | 10 | 0 | 2 | 0 |
| Rover-4.7.2 | коммита выпуска | 12 | 0 | 0 | 0 |
| Copter-4.6.3-tag | тега | 0 | 0 | 8 | 0 |
<!-- results:end -->

Повторяемость: каждая из 152 сборок выполнена ещё в двух–четырёх ранних запусках плана на других
виртуальных машинах GitHub Actions в тех же каталогах; во всех 331 паре «ранний запуск — основной
прогон» дайджесты `.apj` совпали, в том числе у несовпавших прошивок
([`results/early-runs/`](results/early-runs/), [`results/repeats/`](results/repeats/)).

**Находки** (подробно — [`docs/methodology.md`](docs/methodology.md#находки-прогона)):

- **Прошивка зависит от реализации zlib в интерпретаторе Python.** ArduPilot сжимает встроенные
  файлы ROMFS модулем `zlib` интерпретатора, который выполняет сборку. Сжатые блоки есть во всех
  144 официальных прошивках выборки; все совпадают с выводом классического zlib, и ни одна не
  совпала бы при сборке интерпретатором с zlib-ng (Copter 4.7.2 для CubeOrange с zlib-ng — на 112
  байт длиннее официального). В документированной среде сборки ArduPilot этого условия нет.
- **В 11 официальных прошивках зашиты пути каталогов сборочного сервера.** У Pixhawk6X (4.5.7 и
  4.6.3) и CubeOrangePlus (4.6.3) утверждения lwIP передают `__FILE__`, а сервер собирает с
  `waf --out` вне дерева, и в образе оказываются абсолютные пути
  `/mnt/volume_nyc3_01/autotest/APM/APM/modules/lwip/…`. У SPRacingH7 (4.4.4, прошивка во внешней
  флеш-памяти) в образе лежат отладочные данные с каталогом сборки
  `/home/autotest/build/tmp/binaries.build` и тулчейном в `/home/autotest/arm-gcc`. Штатная сборка
  эти прошивки не воспроизводит; с деревом, каталогом сборки и тулчейном в тех же каталогах — все
  11 совпали побитово. В 4.7 ArduPilot добавил `-ffile-prefix-map` и убрал `__FILE__` из
  утверждений lwIP.
- **Архив Copter 4.6.3 отстаёт от тега.** Тег `Copter-4.6.3` указывает на `92b0cd78` — коммит
  перевыпуска 20.11.2025: в первом выпуске тип остался BETA ([объявление](https://discuss.ardupilot.org/t/copter-4-6-3-released/140596)). По снимку
  манифеста все 469 прошивок плат в `stable-4.6.3` собраны из предыдущего коммита `3fc7011a`, из
  `92b0cd78` — только `sitl` и `sitl-heli`. В образах плат зашит тип BETA, рядом лежит
  `firmware-version.txt` с OFFICIAL. Пересборка из коммита, который называет сервер, совпадает:
  образ получается из этого коммита, но отсюда не следует, что коммит и есть выпуск. Ни одна из 8
  плат, собранных из тега, не совпала, поэтому коммит из `git-version.txt` нужно сверять с тегом.
  По снимку манифеста от 03.12.2026 архив не изменился; остальные выпуски исследования и выпуск
  4.7.3 согласованы с тегами ([`results/archive-tags`](results/archive-tags/)). Разработчикам
  сообщено: [ArduPilot/ardupilot#35526](https://github.com/ArduPilot/ardupilot/issues/35526).

## Как это работает

```text
манифест firmware.ardupilot.org ─► план (группы, панель, случайная выборка, зерно = SHA-256 манифеста)
                                     │
для каждой платы:  официальные .apj, git-version.txt, firmware-version.txt
                   исходники по SHA коммита + подмодули ─► waf configure --board ─► waf copter|plane|rover
                   тулчейн gcc-arm-none-eabi-10-2020-q4-major (SHA-256 закреплён), Python 3.11 с классическим zlib
                                     │
                   сверка .apj ─► reproducible | image-identical | not-reproducible
                   при расхождении: области различий, символы ELF, разбор ROMFS, пути сборки в образе
                   аттестация in-toto, предикат urn:scii:predicate:rebuild:v1
```

| Модуль | Роль |
|---|---|
| `aprepro/manifest.py`, `aprepro/plan.py` | манифест прошивок, группы и выборка плат |
| `aprepro/source.py`, `aprepro/toolchain.py`, `aprepro/build.py` | исходники по коммиту, тулчейн, сборка |
| `aprepro/apj.py`, `aprepro/compare.py`, `aprepro/diagnose.py` | разбор `.apj`, сверка, разбор расхождений по ELF и ROMFS |
| `aprepro/attest.py`, `aprepro/report.py` | аттестация пересборки, сводка |

## Запуск

### В GitHub Actions

Workflow [`rebuild`](.github/workflows/rebuild.yml) запускается вручную (Actions → rebuild → Run
workflow): каждая группа плана — отдельная задача на `ubuntu-24.04`. Результаты в JSON (без
двоичных файлов) — артефакт `results-all`, сводка — в итогах запуска. Параметры `groups` и
`boards` сужают прогон; `src_root`, `out_dir` и `variant` задают вариант прогона — например,
дерево в каталоге сборочного сервера и сборку вне дерева, — результаты которого ложатся в
`results/<variant>/`. Параметр `attest` включает бесключевую подпись аттестаций пересборки через
Sigstore; подпись попадает в публичный журнал прозрачности Rekor навсегда, поэтому по умолчанию
выключена.

### Локально

Нужны Linux x86_64, Python 3.11 (для групп линейки 4.4 — 3.10: waf из 4.4 несовместим с 3.11, и
инструмент сверяет версию интерпретатора с планом), git, tar и bzip2, около 1,5 ГБ на исходники
одного коммита со сборкой и 0,7 ГБ на тулчейн. Сборка одной платы на двух ядрах — около 6 минут.

```bash
python3.11 -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r ci/requirements-build.txt && pip install -e ".[test]"
python -c "import zlib; print(zlib.ZLIB_RUNTIME_VERSION)"   # не должно быть zlib-ng
aprepro run plans/study-2026-11.json --group Copter-4.7.2 --board CubeOrange
aprepro report plans/study-2026-11.json
```

Если системный Python собран с zlib-ng (например, в Fedora с версии 40 системный zlib заменён
совместимым zlib-ng — [Changes/ZlibNGTransition](https://fedoraproject.org/wiki/Changes/ZlibNGTransition)),
возьмите интерпретатор с классическим zlib, например `uv python install 3.11`.

Прошивки 4.5 и 4.6 для плат с сетевым стеком lwIP (Pixhawk6X, CubeOrangePlus и др.) совпадают с
официальными только при тех же путях исходников, что на сборочном сервере: дерево в
`/mnt/volume_nyc3_01/autotest/APM/APM` и каталог сборки вне дерева (как у
`Tools/scripts/build_binaries.py`):

```bash
sudo mkdir -p /mnt/volume_nyc3_01/autotest && sudo chown "$USER" /mnt/volume_nyc3_01/autotest
aprepro run plans/study-2026-11.json --group Copter-4.5.7 --board Pixhawk6X \
  --src-root /mnt/volume_nyc3_01/autotest/APM/APM --out-dir /tmp/aprepro-out
```

Другие команды: `aprepro show файл.apj` — метаданные, дайджесты и версия, зашитая в образ;
`aprepro compare официальный.apj пересобранный.apj` — сверка двух файлов; `aprepro plan` —
новый план по свежему манифесту; `aprepro archive --manifest файл` — сверка коммитов прошивок в
архиве сервера с тегами выпусков.

### Проверка подписанной аттестации

Аттестации опубликованного прогона не подписаны: подпись создаётся, только если запустить
`rebuild` с параметром `attest`, и тогда пакет `<плата>.sigstore.json` ложится в результаты рядом с
аттестацией. Проверка такого пакета:

```bash
cosign verify-blob-attestation --type urn:scii:predicate:rebuild:v1 \
  --bundle results/<план>/<группа>/<плата>.sigstore.json \
  --certificate-identity-regexp '^https://github.com/alexqzm/ardupilot-repro/\.github/workflows/rebuild\.yml@' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  arducopter.apj    # официальный файл с firmware.ardupilot.org
```

## Ограничения

Три изделия, четыре линейки и 12 плат на группу; Sub, вертолётные варианты, Tracker, AP_Periph и
форматы кроме `.apj` не проверялись. Среда официального сервера сборки не опубликована —
реализация zlib на нём выведена из того, какой вывод совпадает, каталоги — из путей в официальных
образах. SHA-256 тулчейна закреплён по первой загрузке и сверен с архивом того же выпуска на
сайте Arm: архивы совпадают побитово ([`results/toolchain/`](results/toolchain/)). Состояние архива сервера известно по
снимку манифеста от 06.11.2026; на 02.12.2026 каталоги плат в `stable-4.6.3` датированы 04.11.2025. Совпадение подтверждает происхождение прошивки из коммита, а не
безопасность кода.

## Связанные репозитории

- [scii-gate](https://github.com/alexqzm/scii-gate) — гейт допуска обновлений по графу доказательств; стенд ArduPilot Copter-4.5.7;
- [scii-verify](https://github.com/alexqzm/scii-verify) — квитанция допуска SCII-R v1 и её проверка на устройстве;
- [cps-supply-chain-atlas](https://github.com/alexqzm/cps-supply-chain-atlas) — атлас атак на цепочки поставок ПО КФС;
- [source-match](https://github.com/alexqzm/source-match) — соответствие выпускного архива подписанному тегу.

## In English

Description, findings and instructions in English: [README.en.md](README.en.md).

## Лицензия

Код и документация — Apache License 2.0 ([`LICENSE`](LICENSE)). В репозитории нет кода и двоичных
файлов ArduPilot (GPLv3); `data/manifest-2026-11-06.json.gz` — снимок манифеста firmware.ardupilot.org,
сохранённый для воспроизводимости выборки. Как ссылаться — [`CITATION.cff`](CITATION.cff).
