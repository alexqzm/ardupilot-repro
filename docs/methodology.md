# Methodology

## Question

Can one obtain, bit for bit, the firmware published on
[firmware.ardupilot.org](https://firmware.ardupilot.org) from nothing but ArduPilot's public source
code and documentation, and under which conditions? A positive answer means that for a real release
chain of cyber-physical system software (a drone autopilot) the evidence items s23 "reproducible
build" and s24 "independent verification rebuild" of the SCII evidence graph
([scii-gate](https://github.com/alexqzm/scii-gate)) can be produced: a verifier who receives
nothing from the supplier can rebuild the release and compare digests.

A build counts as reproducible in the sense of
[reproducible-builds.org](https://reproducible-builds.org/docs/definition/): given the same source
code, build environment and build instructions, any party obtains bit-identical artifacts. The
artifact here is the `.apj` file that ground stations load into the autopilot, and the internal
flash image inside it.

## Population and sample

The population is the stable releases listed in the firmware.ardupilot.org manifest
(`manifest.json.gz`). The manifest snapshot is in
[`data/manifest-2026-11-06.json.gz`](../data/manifest-2026-11-06.json.gz): downloaded on
6 November 2026 at 18:00 UTC, server Last-Modified 6 November 2026 17:14:26 GMT, SHA-256
`ca5c3a1cc65baa5d8412babfb3a1be4a933bdb32d152e4565285a8d6b8b94b6a`, 103,265 entries.

**Releases.** The last release of each stable line 4.4–4.7 for Copter, Plane and Rover: Copter and
Plane 4.4.4, 4.5.7, 4.6.3, 4.7.2; Rover 4.4.0, 4.5.7, 4.6.3, 4.7.2. In total 12 groups "vehicle ×
release". Variants with another file name (`arducopter-heli.apj` and the like) are not in the
sample.

**Boards.** Each group has the eight boards of a fixed panel, where the release has them, and four
random boards from the rest. The panel consists of common boards from different STM32 families,
chosen by the author: CubeOrange, CubeOrangePlus, Pixhawk6X, MatekH743 (H7); Pixhawk4, CubeYellow
(F7); CubeBlack, MatekF405-Wing (F4). The random part is deterministic: boards are ranked by the
SHA-256 of the string `seed:vehicle:version:board`, and the first four are taken. The seed is the
SHA-256 of the manifest snapshot, so the draw is fixed by the snapshot, whose date the author
chose, and anyone can repeat it.

**The "from tag" group.** The thirteenth group, `Copter-4.6.3-tag`, builds the panel from the
commit of the tag `Copter-4.6.3` instead of the commit named in the official files (see "Findings
before the main run").

The plan, 13 groups and 152 builds, is fixed in
[`plans/study-2026-11.json`](../plans/study-2026-11.json) and was committed before the first build.
Its targets and seed did not change afterwards, only how it is executed (see "Runs"). CI checks
that the plan can be regenerated from the manifest snapshot and the ArduPilot tags.

## Procedure

For each board of a group (`aprepro run`):

1. **Source code.** The commit that the manifest names for this firmware is fetched by its SHA
   (`git fetch --depth 1 origin <sha>`), with submodules at the commits pinned in the tree. The tag
   is used only for comparison with the commit.
2. **Official files.** `.apj`, `git-version.txt`, `firmware-version.txt` and `.elf` from the
   firmware directory on firmware.ardupilot.org; the ELF file is needed to check the ROMFS and the
   paths in the image and to diagnose mismatches.
3. **Toolchain.** `gcc-arm-none-eabi-10-2020-q4-major` (GCC 10.2.1 20201103), which
   `Tools/environment_install/install-prereqs-ubuntu.sh` prescribes in all four lines. The archive
   is taken from firmware.ardupilot.org and checked against SHA-256
   `21134caa478bbf5352e239fbc6e2da3038f8d2207e089efc96c3b55f1edcd618`. ArduPilot publishes no
   checksums next to the archive; the value was measured at the first download and equals the one
   pinned in scii-gate. On 4 December 2026 the same release was downloaded from Arm's site
   (developer.arm.com, file dated 8 December 2020): the archive is byte-identical to the one on
   firmware.ardupilot.org and matches the pinned SHA-256; MD5 `8312c4c91799885f222f663fc81f9a31`
   ([`results/toolchain/`](../results/toolchain/), workflow `evidence`).
4. **Python.** 3.11 for lines 4.5–4.7 and 3.10 for 4.4: waf from ArduPilot 4.4 opens files in mode
   `'rU'`, which Python 3.11 removed. The packages from `install-prereqs-ubuntu.sh` that the build
   needs (empy 3.3.4 and others) are pinned with versions and hashes in
   [`ci/requirements-build.txt`](../ci/requirements-build.txt). The interpreter must be linked with
   classic zlib (see below); CI checks this.
5. **Build.** The `build/` directory is removed, then `./waf configure --board <board>` and
   `./waf copter|plane|rover` run in the root of the tree, as in ArduPilot's `BUILD.md`, with
   default options. The source tree and the toolchain lie in a temporary directory of the runner.
6. **Comparison.** Verdict: `reproducible`, the `.apj` files are bit-identical; `image-identical`,
   the images are identical and the `.apj` metadata differ; `not-reproducible`, the images differ;
   `error`, the build or a download failed. For boards whose firmware runs entirely from external
   flash (empty `image` field), the `extf_image` is compared. For differing images the tool records
   the differing regions with nearby printable strings, and from the ELF files the symbols that
   differ in size, a block-wise ROMFS analysis and the build directory paths in both images.
7. **Sensitivity to zlib.** For each firmware file, the ROMFS blocks are extracted from the
   official ELF file; the content of each compressed block is recompressed with the zlib of the run
   environment and with zlib-ng (the [zlib-ng](https://pypi.org/project/zlib-ng/) bindings for
   Python) using the parameters of `embed.py`, and compared with the official stream. No build is
   needed for this, so the check covers all firmware files of the sample.
8. **Paths in the image.** The loadable sections of the official and the rebuilt ELF file are
   searched for path strings: paths to files of the ArduPilot tree, absolute or relative to the
   build directory (the tree root is the part of the path before `libraries/`, `modules/` and the
   other top-level directories), and absolute directories with at least three components, that is,
   build and toolchain directories from debug data. Shorter ones occur as random bytes of the image
   that look like a path (`/HBF/K9F`).
9. **Attestation.** An in-toto v1 statement with the predicate `urn:scii:predicate:rebuild:v1`,
   the one that scii-gate checks for s23 and s24: the commit, the toolchain SHA-256, who rebuilt,
   the digests of the rebuilt and the checked image, the result MATCH or MISMATCH, and the
   environment conditions that the result depends on (`environment`: the interpreter's zlib; the
   source, build and toolchain directories). In CI it can optionally be signed with a keyless
   Sigstore signature (cosign; an entry in the public Rekor log).

Separately for each group, the tag commit is compared with the build commit, and the release type
in `firmware-version.txt` with the type embedded in the image (the `AP_FWVersion` structure).

**Main run environment:** GitHub Actions, `ubuntu-24.04`, Python from `actions/setup-python`
(version from the group's entry in the plan). Each group is a separate job; the interpreter's zlib
version, the compiler and the number of cores are recorded in `results/<plan>/<group>/_group.json`.

## Run variants

A cause found by the diagnosis is checked by rebuilding the same boards with a changed condition
(`aprepro run --src-root`, `--out-dir`, `--toolchain-dir`; the `variant` input of the `rebuild`
workflow). The results of a variant are in `results/<variant>/`; the summary lists them in the
table "Causes confirmed by variant rebuilds".

| Variant | Run | What changed | Boards |
|---|---|---|---|
| `zlib-ng` | local, 6 November 2026 | Python 3.11.18 with zlib-ng (`1.3.1.zlib-ng`) | Copter-4.7.2: CubeOrange |
| `build-path` | [42287280730](https://github.com/alexqzm/ardupilot-repro/actions/runs/42287280730), `fd5b9f7` | tree in `/mnt/volume_nyc3_01/autotest/APM/APM`, out-of-tree build (`--out /tmp/aprepro-out`) | Pixhawk6X and CubeOrangePlus in the 4.5.7 and 4.6.3 groups |
| `server-layout` | [42290481338](https://github.com/alexqzm/ardupilot-repro/actions/runs/42290481338), `cadd1de` | the same tree, build directory `/home/autotest/build/tmp/binaries.build`, toolchain in `/home/autotest/arm-gcc` | SPRacingH7 in Copter-4.4.4 and Plane-4.4.4 |

The directory layout, that is, the locations of the source tree, the build directory and the
toolchain, is treated as one condition, because a build server fixes all three together. The build
server's directories are not published anywhere: they were taken from the paths embedded in the
official images and from `Tools/scripts/build_binaries.py`, with which ArduPilot builds its
releases.

## Runs

The main set of results (`results/study-2026-11/`) is run
[42298809011](https://github.com/alexqzm/ardupilot-repro/actions/runs/42298809011) of 6 November
2026, commit `26d9bdc`: all 13 groups with one version of the tool.

The first run (42274617056, 6 November 2026) was aborted: after a build the tool removed only the
board's directory, so waf refused to build the next board of the group, and Python 3.11 did not work
for line 4.4. Before any results were obtained, the plan changed only in how it is executed (the
`python` field of the groups); the groups and boards stayed the same. Runs 42276130906 (`3c1000c`),
42277928415 (`35b26f8`), 42284373594 (`50effb8`) and 42290492511 (`cadd1de`) built the same boards
while bugs of the tool were being fixed: interrupted downloads, submodule initialization, boards
with firmware in external flash, recognition of build paths. Their build procedure is the same;
they are not part of the summary and were used to check repeatability (below). Run 42287269149
(`fd5b9f7`) was cancelled after the diagnosis was improved.

## Findings before the main run

**The zlib implementation in the Python interpreter affects the firmware.** ArduPilot embeds ROMFS
files in the firmware (bootloader, default parameters, `hwdef.dat`, co-processor firmware) and
compresses them at build time with the interpreter (`Tools/ardupilotwaf/embed.py`): up to and
including 4.5 with `gzip.GzipFile(compresslevel=9, mtime=0)`, from 4.6 with
`zlib.compressobj(level=9, wbits=-15, memLevel=9)`. In both cases the compression is done by the
zlib library that Python is linked with, and classic zlib and zlib-ng produce different deflate
streams for the same content. A check on Copter 4.7.2 for CubeOrange (commit `fb773567`) on
6 November 2026, on a machine whose Python interpreters are linked with zlib-ng 1.3.1:

- built with zlib-ng, the image is 112 bytes longer than the official one (1,645,148 against
  1,645,036), with 1,388 differing regions and 214,798 differing bytes: addresses shift after the
  ROMFS blocks;
- by the ELF symbol tables, only the five blocks `ap_romfs_0…4` differ in size; their decompressed
  content is bit-identical to the official one;
- the official blocks are bit-identical to the output of classic zlib 1.3.2 (Python 3.11 from
  python-build-standalone) and differ from the output of zlib-ng;
- a build of the same tree by an interpreter with classic zlib 1.3.2 gave an `.apj` file
  bit-identical to the official one (SHA-256 `95ab5dee46134dd1…`).

For Copter 4.5.7 on CubeOrange (ROMFS in gzip), by the official ELF file: classic zlib 1.3.2
reproduces all five blocks, zlib-ng only the shortest one (`defaults.parm`, 268 bytes).

The dependence on the zlib implementation is not mentioned in `install-prereqs-ubuntu.sh`: it pins
the toolchain and empy, but not the library that Python is linked with. On distributions where
zlib has been replaced by zlib-ng (Fedora since release 40,
[Changes/ZlibNGTransition](https://fedoraproject.org/wiki/Changes/ZlibNGTransition); the page
notes that the compressed output of zlib-ng may differ from that of zlib), the documented build
with ROMFS does not reproduce the official firmware.

**The Copter 4.6.3 archive lags behind its tag.** The tag `Copter-4.6.3` points to `92b0cd78`
("Copter: version to 4.6.3 official fix", 11 November 2025), which changes one line of
`ArduCopter/version.h`: `FW_TYPE FIRMWARE_VERSION_TYPE_BETA` → `FIRMWARE_VERSION_TYPE_OFFICIAL`.
This is the commit of the re-release: according to the
[release announcement](https://discuss.ardupilot.org/t/copter-4-6-3-released/140596), Copter 4.6.3
came out on 4 November 2025 and was re-released on 20 November 2025 because the release type had
remained BETA; there are no functional changes, and the hash changed from `3fc7011` to `92b0cd7`.
In the manifest snapshot, all 469 `.apj` files of the directory `Copter/stable-4.6.3`
(236 `arducopter.apj` and 233 `arducopter-heli.apj`) are recorded with the commit `3fc7011a`
("Plane: version to 4.6.3", 3 November 2025); only `sitl` and `sitl-heli` come from `92b0cd78`. All
12 boards of the Copter-4.6.3 group rebuilt from `3fc7011a` matched the official files (two of
them with the server's directories). In the official image for CubeOrange the `AP_FWVersion`
structure holds the type BETA, while `firmware-version.txt` next to it says
`4.6.3-FIRMWARE_VERSION_TYPE_OFFICIAL`. According to the snapshot, the re-release did not reach the
board firmware in the archive: whoever downloaded Copter 4.6.3 for a flight controller on
6 November 2026 got the first build. A match with the commit that the server names shows that the
image is what that commit builds into, not that this commit is the release: for that, the commit
in `git-version.txt` has to be compared with the tag. On 2 December 2026 the board directories in
`stable-4.6.3` on the server were dated the day of the first release, 4 November 2025 (Tue Nov 4
09:13:02 2025), which agrees with the manifest snapshot.

## Findings of the main run

**Summary.** Of the 144 official firmware files rebuilt from the commit named in the official
files, 133 matched bit for bit and 11 did not; there were no errors. In the random part of the
sample 46 of 48 matched: the 95% Wilson interval for the share of reproducible firmware in the
releases of the plan is 86.0–98.8%. The interval treats the 48 draws as independent; they fall on
42 boards, and both mismatches are one board, SPRacingH7, in Copter and Plane 4.4.4, so the
outcomes cluster and the interval is too narrow. All 11 mismatches are explained by directory paths
of the build server in the image, and all 11 firmware files matched bit for bit when rebuilt in the
same directories (variants `build-path` and `server-layout`). Line 4.7 matched completely: 36 of
36. Full tables: [`results.md`](results.md).

**Directory paths of the build server in the image.** Some official firmware files contain strings
with file system paths of the server that built them. The official firmware is built by
`Tools/scripts/build_binaries.py`: `waf configure --board <board> --out <directory>`, with the build
directory outside the source tree. The documented build according to `BUILD.md` works in `build/`
inside the tree. The paths enter the image in two ways.

1. *`__FILE__` in lwIP assertions (4.5 and 4.6, boards with the network stack).* The macro
   `LWIP_PLATFORM_ASSERT` in `libraries/AP_Networking/config/lwipopts.h` passes `__FILE__`
   ([4.5.7](https://github.com/ArduPilot/ardupilot/blob/2a3dc4b7bf2507120f7378a7b2fde73185e0c325/libraries/AP_Networking/config/lwipopts.h#L387),
   [4.6.3](https://github.com/ArduPilot/ardupilot/blob/3fc7011a7d3dc047cbb17d8bd98ee94577d144c6/libraries/AP_Networking/config/lwipopts.h#L393)).
   Waf passes the compiler the path of a source file relative to the build directory if the two
   have a common ancestor below the root, and an absolute path if their only common ancestor is
   `/` (`waflib/Node.py`, `path_from`). On the server the build directory is outside the tree, and
   the image contains absolute paths such as
   `/mnt/volume_nyc3_01/autotest/APM/APM/modules/lwip/src/core/tcp.c`; a build in `build/` gives
   `../../modules/lwip/src/core/tcp.c`, 31 characters shorter for each string.
2. *Debug data in the image (SPRacingH7).* This board executes its firmware from external flash
   (linker script `common_extf.ld`), and the loadable `.text` section of the official image holds
   debug data of the ChibiOS startup and board objects, which normally stays in the non-loadable
   `.debug_*` sections. Which linker rule puts them there has not been established. In the
   SPRacingH7 4.4.4 image these are the build directory
   `/home/autotest/build/tmp/binaries.build/SPRacingH7`, the include directories of the toolchain
   `/home/autotest/arm-gcc/gcc-arm-none-eabi-10-2020-q4-major/…` and paths to the tree relative to
   the build directory, `../../../../../../mnt/volume_nyc3_01/autotest/APM/APM/…`. Which of the
   three directories a match requires was not tested: the `server-layout` variant placed all three.

ArduPilot 4.7 removes the first mechanism: lwIP assertions pass only the line number, and the build
adds `-ffile-prefix-map`
([`boards.py`](https://github.com/ArduPilot/ardupilot/blob/fb773567896014da007bca58358704d4a0d8516f/Tools/ardupilotwaf/boards.py#L514-L528),
[`lwipopts.h`](https://github.com/ArduPilot/ardupilot/blob/fb773567896014da007bca58358704d4a0d8516f/libraries/AP_Networking/config/lwipopts.h#L401-L409)).
This is what [reproducible-builds.org](https://reproducible-builds.org/docs/build-path/)
recommends: paths embedded through `__FILE__` are remapped with `-fmacro-prefix-map` or
`-ffile-prefix-map` (GCC 8 and later); building in a fixed directory is a workaround. An ArduPilot
user reported the symptom in 2019, image sizes that changed with the length of the build path,
without finding its cause
([forum thread](https://discuss.ardupilot.org/t/arducopter-waf-build-repeatability/37182)).

**The zlib dependence concerns every firmware file of the sample.** Compressed ROMFS blocks are
present in all 144 official firmware files, all of them equal the output of the run environment's
classic zlib (1.3), and in each file zlib-ng 2.3.3 would produce a different stream in at least one
block. So none of these firmware files would be reproduced if ROMFS were compressed with this
version of zlib-ng.

**Build from the Copter-4.6.3 tag.** None of the 8 panel boards built from the tag commit
`92b0cd78` matched the official files. For the six boards without lwIP, two regions of the image
differ, 35–38 bytes: the version string with the short commit hash (`ArduCopter V4.6.3 (3fc7011a)`
against `(92b0cd78)`) and the `AP_FWVersion` structure, which among other things holds the release
type, BETA in the official firmware and OFFICIAL in the one built from the tag; in the `.apj`, the
field `git_identity` differs. For Pixhawk6X and CubeOrangePlus the build directory paths come on
top. The difference is explained by the re-release (see "The Copter 4.6.3 archive lags behind its
tag").

**Repeatability.** Each of the 152 builds of the main run was also run in two to four earlier runs
(42276130906, 42277928415, 42284373594, 42290492511) on other GitHub Actions virtual machines, in
the same directories (`<work>/src/<commit>`, `<work>/toolchain`): 331 pairs "early run – main run"
(127 builds were repeated in two early runs, 23 in three, 2 in four). The digests of the rebuilt
`.apj` files agree in all pairs, including for firmware that did not match the official files.
Another 34 early builds failed and gave no digest (32 in 42276130906, 2 in 42277928415). The
artifacts of the early runs are in [`results/early-runs/`](../results/early-runs/), the comparison
in [`results/repeats/`](../results/repeats/) (`ci/collect_repeats.py`). Before version 0.1.3 this
paragraph said 326 pairs; that count was not saved and cannot be reproduced from the artifacts. A
local build of Copter 4.5.7 for Pixhawk6X on another machine (Python 3.11.15 with classic zlib
1.3.2, tree in `/mnt/volume_nyc3_01/autotest/APM/APM`, build in `build/`) gave the same `.apj` as CI
(SHA-256 `a0d177de…`): with an in-tree build, the location of the tree does not affect the image.

## Limitations

- Sample: three vehicle types, four release lines, 12 boards per group; Sub, helicopter variants,
  Tracker, AP_Periph and formats other than `.apj` (`.hex` with the bootloader, `.abin`) were not
  checked.
- The environment of the official build server is not published. Its zlib implementation is
  inferred from which output matches; the source, build and toolchain directories from the paths
  in the official images and the code of `build_binaries.py`. A match under these conditions shows
  that nothing else differs, but does not describe the rest of the server's environment.
- Which linker rule puts debug data into the loadable section of the SPRacingH7 image has not been
  established.
- The run variants check only the boards that did not match in the main run (and the control
  CubeOrangePlus 4.5.7); the other firmware files were not rebuilt with the server's directories.
- The toolchain SHA-256 was pinned at the first download from firmware.ardupilot.org and checked
  against the archive of the same release on Arm's site: the ArduPilot server distributes Arm's
  release unchanged. Arm's release itself was not checked.
- The result concerns the files on the server at the date of the run; ArduPilot may rebuild and
  replace the files of a release.
- A match confirms that the firmware is built from the named commit with this toolchain, not that
  the source code is safe.

## Relation to SCII

- **s23, s24.** An independent rebuild is feasible for real CPS firmware: 133 of 144 official
  firmware files matched with the documented build, the other 11 with the build server's
  directories. The verifier needs these inputs: the commit (from `git-version.txt` or
  `git_identity`, checked against the tag), the toolchain, the zlib implementation of the
  interpreter and, for boards with lwIP in 4.5–4.6 and boards with firmware in external flash, the
  source, build and toolchain directories. The last two inputs are not part of ArduPilot's
  documented build environment, so a provenance attestation that does not list them is incomplete.
  Here they could be recovered from the official image itself, but in general the supplier must
  either list them in the attestation or make the build independent of paths (`-ffile-prefix-map`,
  as in ArduPilot 4.7).
- **s14.** The Copter 4.6.3 case: the tag points to the commit of the re-release, the archive to the
  commit of the first build. A signed tag (ArduPilot's tags are lightweight and unsigned) does not
  by itself bind the image to the source code, but it makes the developers' choice of the release
  commit verifiable even if a repository account is compromised; a divergence of the archive from it
  is a finding that needs an explanation.
- **s52.** The release type is part of the version number `svn` of the SCII-R v1 receipt
  (`fw_type`); for Copter 4.6.3 it is BETA in the image although the release is stable.
