# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow
[SemVer](https://semver.org/). Before 1.0 the formats of the plan and of the results may change.

## [Unreleased]

## [0.1.3] — 2026-12-04

Zenodo archive of the release: [doi:10.5281/zenodo.24825752](https://doi.org/10.5281/zenodo.24825752).

The data that the paper on rebuilding ArduPilot firmware relies on and that the 0.1.2 archive did
not contain, and the documentation in English.

### Added
- Results of the early runs of the plan `study-2026-11` (42276130906, 42277928415, 42284373594,
  42290492511), the `results-all` artifacts in `results/early-runs/`, and their comparison with the
  main run in `results/repeats/` (`ci/collect_repeats.py`, workflow `evidence`): each of the 152
  builds was repeated in two to four early runs, and the `.apj` digests agree in all 331 pairs.
- Comparison of the toolchain archive `gcc-arm-none-eabi-10-2020-q4-major` with the same archive on
  Arm's site (`results/toolchain/`): it is byte-identical to the archive on firmware.ardupilot.org
  and matches the pinned SHA-256.
- Command `aprepro archive`: compares the commits of the `.apj` files of stable releases in the
  manifest with the commits of the release tags.
- Manifest snapshot of 3 December 2026 (`data/manifest-2026-12-03.json.gz`) and the archive check
  against the tags for the snapshots of 6 November and 3 December 2026 (`results/archive-tags`): of
  the releases of the study only Copter-4.6.3 diverges, and release 4.7.3 is consistent with its tags
  for Copter, Plane and Rover. The findings of the study were reported to the ArduPilot developers in
  issues [#35525](https://github.com/ArduPilot/ardupilot/issues/35525) (zlib),
  [#35526](https://github.com/ArduPilot/ardupilot/issues/35526) (Copter 4.6.3 archive) and
  [#35527](https://github.com/ArduPilot/ardupilot/issues/35527) (paths in SPRacingH7).

### Changed
- The documentation is in English only: README, methodology, the READMEs of the result
  directories, this changelog, `CITATION.cff`, `.zenodo.json` and the package description.
  `README.en.md` is merged into `README.md`. The raw artifacts of the early runs and the note in the
  metadata of the 3 December snapshot are kept as recorded, in Russian.
- `aprepro report` and `aprepro archive` write their tables and text in English; `docs/results.md`
  and the results block of the README are regenerated. Percentages are written as `86.0%`.
- README: repeatability of the builds and the toolchain check against Arm's archive.

### Fixed
- Methodology: 331 pairs of repeated builds, not 326, and two to four early repeats per build. The
  earlier count was not saved and cannot be reproduced from the artifacts of the early runs.

## [0.1.2] — 2026-12-02

Zenodo archive of the release: [doi:10.5281/zenodo.24742169](https://doi.org/10.5281/zenodo.24742169).

### Changed
- The Copter 4.6.3 case in the README and the methodology: the tag points to the commit of the
  re-release of 20 November 2025
  ([announcement](https://discuss.ardupilot.org/t/copter-4-6-3-released/140596)), while the
  `stable-4.6.3` archive lags behind it according to the manifest snapshot: the board firmware was
  built from `3fc7011a`, and only `sitl` and `sitl-heli` from `92b0cd78`. A match with the commit
  that the server names shows that the image is what that commit builds into, not that the commit is
  the release.
- The attestation predicate gained the fields `source.tagCommit` (the commit of the release tag) and
  `environment.python` (the interpreter version); the predicate type is unchanged. The attestations
  of the main run and of the variants were reissued from the stored results with `aprepro attest`,
  without rebuilding; the `builder` id is unchanged, the run in which the builds were made. Fields
  missing from the results of early variants (`toolchainDir` for `build-path`, the whole
  `environment` block for the local `zlib-ng` build) are written as `null`.
- CI compares the plan with the manifest snapshot without the `"tool"` field: the plan was made with
  version 0.1.0.
- README: the signature verification example applies to a run with `attest`; the published run is
  not signed.

### Added
- `README.en.md`: the study, its findings and how to run it, in English.
- Command `aprepro attest`.

## [0.1.1] — 2026-12-01

A re-release of the same commit as 0.1.0, because Zenodo did not issue a DOI for 0.1.0. Zenodo archive
of release 0.1.1: [doi:10.5281/zenodo.24719243](https://doi.org/10.5281/zenodo.24719243). Code,
data and the version number in the files (0.1.0) are unchanged: the number is part of the plan
(`"tool"`), and CI compares the plan with the manifest snapshot.

## [0.1.0] — 2026-12-01

### Added
- The `aprepro` tool: the firmware.ardupilot.org manifest, a plan with a fixed panel of boards and a
  deterministic sample, source at a commit, a toolchain with a pinned SHA-256, the waf build,
  comparison of `.apj` files, diagnosis of mismatches by ELF and ROMFS, in-toto attestations with
  the SCII rebuild predicate, a summary with Wilson intervals.
- The plan `plans/study-2026-11.json` (13 groups, 152 builds) and the manifest snapshot of
  6 November 2026.
- The `rebuild` workflow for GitHub Actions: the groups of a plan in parallel, a check for classic
  zlib, optional keyless signing of the attestations.
- Methodology and the findings before the run: the dependence of the firmware on the zlib
  implementation in Python, the Copter-4.6.3 tag and the release type in the image.
- Check of the sensitivity to zlib on the official ELF files: the ROMFS blocks are recompressed with
  the environment's zlib and with zlib-ng.
- Build paths in the images: `build_paths` finds, in the loadable sections of an ELF file, paths to
  files of the ArduPilot tree (absolute through `__FILE__`, and relative from debug data) and build
  and toolchain directories (at least three components: shorter ones occur as random bytes of the
  image); the cause `build-path` in the diagnosis.
- `aprepro run --src-root`, `--out-dir` and `--toolchain-dir`: the tree, a build directory outside
  the tree (`waf configure --out`, as in `Tools/scripts/build_binaries.py`) and the toolchain in given
  directories; the conditions are recorded in the result and in the attestation predicate
  (`environment`).
- Results: the main run 42298809011 (152 builds, `results/study-2026-11/`), the variants
  `build-path` (42287280730) and `server-layout` (42290481338); the methodology gained the findings
  of the run and the repeatability check.
- Run variants `results/<variant>/<plan>/` and the table of causes confirmed by variant rebuilds in
  the summary; the `rebuild` workflow gained the inputs `boards`, `src_root`, `out_dir`,
  `toolchain_dir` and `variant`.

### Fixed
- The build always removes the whole `build/` directory: after the directory of one board was
  removed, waf did not build the next one (aborted run 42274617056).
- The 4.4 line is built with Python 3.10 (the `python` field of the plan's groups): waf from 4.4 does
  not work with 3.11.
- All submodules of the tree are initialized: the 4.4 build needs `modules/uavcan`.
- Downloads are retried when the response is cut off (`IncompleteRead`); an unexpected error on one
  board does not abort the group.
- Boards whose whole firmware is in external flash (SPRacingH7: empty `image`, the image in
  `extf_image`) are compared by the extf image instead of being dropped as "a file without an
  image".
- The `rebuild` artifacts contain only the results of their own run: earlier they also included the
  `results/` directory of the repository.
- `requires-python >= 3.10`: the tool also runs the groups of the 4.4 line (Python 3.10); CI tests
  3.10, 3.11 and 3.13.
- The bounds of the Wilson interval are rounded once, on output. The summary stored them with four
  digits and rounded them again on output, so for 46 of 48 the upper bound came out as 98.9% instead
  of 98.8% (README, `docs/results.md`, `docs/methodology.md`).
