# ardupilot-repro

[![CI](https://github.com/alexqzm/ardupilot-repro/actions/workflows/ci.yml/badge.svg)](https://github.com/alexqzm/ardupilot-repro/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24825752.svg)](https://doi.org/10.5281/zenodo.24825752)

Reproducibility of the official [ArduPilot](https://ardupilot.org) firmware: can anyone who has
only the public source code rebuild, bit for bit, the firmware published on
[firmware.ardupilot.org](https://firmware.ardupilot.org)? The `aprepro` tool rebuilds firmware
from the release commit with a pinned toolchain, compares it with the official file, explains
mismatches and emits a rebuild attestation, the evidence s24 "independent verification rebuild"
for the [scii-gate](https://github.com/alexqzm/scii-gate) admission gate.

The study is part of a doctoral dissertation on the integrity of software build and update chains
of cyber-physical systems based on an evidence graph. It checks whether the evidence items s23
"reproducible build" and s24 "independent verification rebuild" can be produced for the real
release chain of drone autopilot software, and under which conditions. The method is described in
[`docs/methodology.md`](docs/methodology.md), the full results are in
[`docs/results.md`](docs/results.md).

## Results

The plan was fixed before the first build: 12 groups "vehicle × release" (Copter and Plane 4.4.4,
4.5.7, 4.6.3 and 4.7.2; Rover 4.4.0, 4.5.7, 4.6.3 and 4.7.2), each with a fixed panel of 8 boards
and 4 randomly drawn boards, plus one group built from a release tag: 152 builds. The main run used
the manifest snapshot of 6 November 2026 and GitHub Actions runners with `ubuntu-24.04`.

<!-- results:begin -->
Official firmware files rebuilt from the release commits: 144; bit-identical: 133, identical images only: 0, different: 11.
Random part of the sample: 46 of 48 reproducible, 95% Wilson interval 86.0% to 98.8%.

| Group | Built from | Bit-identical | Image only | Different | Error |
|---|---|---|---|---|---|
| Copter-4.4.4 | release commit | 11 | 0 | 1 | 0 |
| Copter-4.5.7 | release commit | 11 | 0 | 1 | 0 |
| Copter-4.6.3 | release commit | 10 | 0 | 2 | 0 |
| Copter-4.7.2 | release commit | 12 | 0 | 0 | 0 |
| Plane-4.4.4 | release commit | 11 | 0 | 1 | 0 |
| Plane-4.5.7 | release commit | 11 | 0 | 1 | 0 |
| Plane-4.6.3 | release commit | 10 | 0 | 2 | 0 |
| Plane-4.7.2 | release commit | 12 | 0 | 0 | 0 |
| Rover-4.4.0 | release commit | 12 | 0 | 0 | 0 |
| Rover-4.5.7 | release commit | 11 | 0 | 1 | 0 |
| Rover-4.6.3 | release commit | 10 | 0 | 2 | 0 |
| Rover-4.7.2 | release commit | 12 | 0 | 0 | 0 |
| Copter-4.6.3-tag | tag | 0 | 0 | 8 | 0 |
<!-- results:end -->

The Wilson interval treats the 48 random draws as independent. They fall on 42 boards, and both
mismatches are one board, SPRacingH7, in Copter and Plane 4.4.4, so the interval is too narrow.

Repeatability: each of the 152 builds was also run in two to four earlier runs of the plan on other
GitHub Actions virtual machines with the same directory layout; in all 331 pairs of an early run
and the main run the `.apj` digests agree, for mismatching images too. Another 34 early builds
failed and gave no digest. The artifacts of the early runs are in
[`results/early-runs/`](results/early-runs/), the comparison in
[`results/repeats/`](results/repeats/) (`ci/collect_repeats.py`).

## Findings

Details: [`docs/methodology.md`](docs/methodology.md#findings-of-the-main-run).

- **The image depends on the zlib implementation inside Python.** ArduPilot compresses the ROMFS
  files embedded in the image with the `zlib` module of the interpreter that runs the build. All
  144 official images in the sample contain compressed blocks; every block equals the output of
  classic zlib, and none of the images would match if built by an interpreter linked with zlib-ng
  (Copter 4.7.2 for CubeOrange built with zlib-ng is 112 bytes longer than the official image).
  ArduPilot's documented build environment does not mention this condition. Reported to the
  developers in [ArduPilot/ardupilot#35525](https://github.com/ArduPilot/ardupilot/issues/35525).
- **11 official images embed directory names of the build server.** Pixhawk6X (4.5.7 and 4.6.3)
  and CubeOrangePlus (4.6.3) pass `__FILE__` in lwIP assertions, and the server builds with
  `waf --out` outside the source tree, so the images contain absolute paths
  `/mnt/volume_nyc3_01/autotest/APM/APM/modules/lwip/…`. In SPRacingH7 (4.4.4, firmware in external
  flash) the image carries debug data with the build directory `/home/autotest/build/tmp/binaries.build`
  and the toolchain in `/home/autotest/arm-gcc`. The documented build does not reproduce these
  files; with the source tree, build directory and toolchain at the same paths, all 11 match bit for
  bit. In 4.7 ArduPilot added `-ffile-prefix-map` and removed `__FILE__` from the lwIP assertions.
  The SPRacingH7 case is reported in
  [ArduPilot/ardupilot#35527](https://github.com/ArduPilot/ardupilot/issues/35527).
- **The Copter 4.6.3 archive lags behind its tag.** The tag `Copter-4.6.3` points to `92b0cd78`,
  the commit of the re-release of 20 November 2025: the first release had been left marked as beta
  ([announcement](https://discuss.ardupilot.org/t/copter-4-6-3-released/140596)). In the manifest
  snapshot, all 469 board images in `stable-4.6.3` were built from the preceding commit `3fc7011a`;
  only `sitl` and `sitl-heli` come from `92b0cd78`. The board images carry the type BETA, while
  `firmware-version.txt` next to them says OFFICIAL. A rebuild from the commit that the server
  names matches: the image is what that commit builds into, which does not show that this commit is
  the release. None of the 8 boards built from the tag matched, so the commit in `git-version.txt`
  has to be compared with the tag. In the manifest of 3 December 2026 the archive is unchanged; the
  other releases of the study and release 4.7.3 match their tags
  ([`results/archive-tags`](results/archive-tags/)). Reported in
  [ArduPilot/ardupilot#35526](https://github.com/ArduPilot/ardupilot/issues/35526).

## How it works

```text
firmware.ardupilot.org manifest ─► plan (groups, panel, random sample, seed = SHA-256 of the manifest)
                                     │
for each board:    official .apj, git-version.txt, firmware-version.txt
                   source at the commit SHA + submodules ─► waf configure --board ─► waf copter|plane|rover
                   toolchain gcc-arm-none-eabi-10-2020-q4-major (SHA-256 pinned), Python 3.11 with classic zlib
                                     │
                   compare .apj ─► reproducible | image-identical | not-reproducible
                   on a mismatch: differing regions, ELF symbols, ROMFS analysis, build paths in the image
                   in-toto attestation, predicate urn:scii:predicate:rebuild:v1
```

| Module | Role |
|---|---|
| `aprepro/manifest.py`, `aprepro/plan.py` | firmware manifest, groups and board sampling |
| `aprepro/source.py`, `aprepro/toolchain.py`, `aprepro/build.py` | source at a commit, toolchain, build |
| `aprepro/apj.py`, `aprepro/compare.py`, `aprepro/diagnose.py` | `.apj` parsing, comparison, diagnosis by ELF and ROMFS |
| `aprepro/attest.py`, `aprepro/report.py`, `aprepro/archive.py` | rebuild attestation, summary, archive against release tags |

The attestation records the built commit, the release tag and the commit the tag points to
(`source.tagCommit`), the toolchain digest, and an environment block with the Python version, its
zlib version and the source, build and toolchain directories. The attestations in `results/` were
reissued in version 0.1.2 from the stored results with `aprepro attest`, without rebuilding.

## Running

### In GitHub Actions

The [`rebuild`](.github/workflows/rebuild.yml) workflow is started manually (Actions → rebuild →
Run workflow); each group of the plan is a separate job on `ubuntu-24.04`. Results in JSON (no
binaries) are uploaded as the `results-all` artifact, and a summary appears in the run summary. The
`groups` and `boards` inputs narrow the run; `src_root`, `out_dir`, `toolchain_dir` and `variant`
define a run variant, for example the source tree at the build server's path and an out-of-tree
build, whose results go to `results/<variant>/`. The `attest` input enables keyless signing of the
rebuild attestations with Sigstore; the signatures go to the public Rekor transparency log for good,
so the input is off by default.

### Locally

You need Linux x86_64, Python 3.11 (3.10 for the groups of the 4.4 series: waf from 4.4 does not
work with 3.11, and the tool checks the interpreter version against the plan), git, tar and bzip2,
about 1.5 GB for the source of one commit with its build and 0.7 GB for the toolchain. One board
builds in about 6 minutes on two cores.

```bash
python3.11 -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r ci/requirements-build.txt && pip install -e ".[test]"
python -c "import zlib; print(zlib.ZLIB_RUNTIME_VERSION)"   # must not be zlib-ng
aprepro run plans/study-2026-11.json --group Copter-4.7.2 --board CubeOrange
aprepro report plans/study-2026-11.json
```

If the system Python is linked with zlib-ng (Fedora, for example, replaced the system zlib with the
compatible zlib-ng in release 40,
[Changes/ZlibNGTransition](https://fedoraproject.org/wiki/Changes/ZlibNGTransition)), use an
interpreter with classic zlib, for example `uv python install 3.11`.

Firmware of the 4.5 and 4.6 series for boards with the lwIP network stack (Pixhawk6X,
CubeOrangePlus and others) matches the official files only with the same source paths as on the
build server: the tree in `/mnt/volume_nyc3_01/autotest/APM/APM` and the build directory outside
the tree, as in `Tools/scripts/build_binaries.py`:

```bash
sudo mkdir -p /mnt/volume_nyc3_01/autotest && sudo chown "$USER" /mnt/volume_nyc3_01/autotest
aprepro run plans/study-2026-11.json --group Copter-4.5.7 --board Pixhawk6X \
  --src-root /mnt/volume_nyc3_01/autotest/APM/APM --out-dir /tmp/aprepro-out
```

Other commands: `aprepro show file.apj` shows the metadata, digests and the version embedded in
the image; `aprepro compare official.apj rebuilt.apj` compares two files; `aprepro plan` makes a
new plan from a fresh manifest; `aprepro attest` reissues the rebuild attestations from stored
results without rebuilding; `aprepro archive --manifest file` compares the commits of the archived
firmware with the release tags.

### Verifying a signed attestation

The attestations of the published run are not signed: a signature is made only when `rebuild`
runs with the `attest` input, and the bundle `<board>.sigstore.json` then lands in the results next
to the attestation. To verify such a bundle:

```bash
cosign verify-blob-attestation --type urn:scii:predicate:rebuild:v1 \
  --bundle results/<plan>/<group>/<board>.sigstore.json \
  --certificate-identity-regexp '^https://github.com/alexqzm/ardupilot-repro/\.github/workflows/rebuild\.yml@' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  arducopter.apj    # the official file from firmware.ardupilot.org
```

## Limitations

Three vehicle types, four release series and 12 boards per group; Sub, helicopter variants,
Tracker, AP_Periph and formats other than `.apj` were not rebuilt. The environment of the official
build server is not published: its zlib implementation is inferred from which output matches, and
its directories from the paths in the official images. The toolchain SHA-256 is pinned on first
download from firmware.ardupilot.org; the archive of the same release downloaded from Arm's site on
4 December 2026 is byte-identical to it ([`results/toolchain/`](results/toolchain/)), so the server
distributes Arm's release unchanged. The state of the server's archive is known from the manifest
snapshots of 6 November and 3 December 2026; on 2 December 2026 the board directories in
`stable-4.6.3` were dated 4 November 2025. A match confirms that the firmware is built from the
named commit, not that the code is safe.

## Related repositories

- [scii-gate](https://github.com/alexqzm/scii-gate): admission gate for software updates based on
  an evidence graph, with an ArduPilot Copter-4.5.7 test bed;
- [scii-verify](https://github.com/alexqzm/scii-verify): the SCII-R v1 admission receipt and its
  verification on the device;
- [cps-supply-chain-atlas](https://github.com/alexqzm/cps-supply-chain-atlas): atlas of supply chain
  attacks on software of cyber-physical systems;
- [source-match](https://github.com/alexqzm/source-match): matching a release archive with a signed
  tag.

## License and citation

Code and documentation: Apache License 2.0 ([`LICENSE`](LICENSE)). The repository contains no
ArduPilot code or binaries (GPLv3); `data/manifest-2026-11-06.json.gz` and
`data/manifest-2026-12-03.json.gz` are snapshots of the firmware.ardupilot.org manifest kept to make
the sample and the archive check reproducible. How to cite: [`CITATION.cff`](CITATION.cff).
