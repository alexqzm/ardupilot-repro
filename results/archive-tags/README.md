# The firmware server's archive and the release tags

The command `aprepro archive` compares the commit (`git-sha`) of every `.apj` file of a stable
release in the firmware.ardupilot.org manifest with the commit of the tag `<Vehicle>-<version>` in
the ArduPilot repository (`git ls-remote`; for an annotated tag, the commit it points to). All
`.apj` files of the release are counted, including the helicopter variants of Copter; SITL builds
are not in the `.apj` format and are not counted.

```
python -m aprepro archive --manifest data/manifest-2026-12-03.json.gz \
  --manifest-meta data/manifest-2026-12-03.meta.json \
  --release Copter-4.4.4 --release Copter-4.5.7 --release Copter-4.6.3 --release Copter-4.7.2 --release Copter-4.7.3 \
  --release Plane-4.4.4 --release Plane-4.5.7 --release Plane-4.6.3 --release Plane-4.7.2 --release Plane-4.7.3 \
  --release Rover-4.4.0 --release Rover-4.5.7 --release Rover-4.6.3 --release Rover-4.7.2 --release Rover-4.7.3 \
  --json results/archive-tags/2026-12-03.json
```

For the snapshot of the study (`data/manifest-2026-11-06.json.gz`) the same releases without 4.7.3,
which was not yet among the stable releases then; the result is `2026-11-06.json`.

## Snapshot of 3 December 2026

`data/manifest-2026-12-03.json.gz`, SHA-256 `cecd61e330c44c76548f7b83e80796c4cb2597ce5f31660995f87ba22eb079ed`,
downloaded by the author on 3 December 2026 at about 09:20 UTC. It was downloaded in a browser, so
the time is accurate to about ±5 minutes and the server's Last-Modified header was not kept. The
metadata file `data/manifest-2026-12-03.meta.json` records this in a note in Russian, which
`aprepro archive` copied into `2026-12-03.json`; both files are kept as recorded.

| Release | Tag commit | .apj files | From the tag commit | Other commits | Consistent |
|---|---|---|---|---|---|
| Copter-4.4.4 | `db53a28f` | 304 | 304 | — | yes |
| Copter-4.5.7 | `2a3dc4b7` | 371 | 371 | — | yes |
| Copter-4.6.3 | `92b0cd78` | 469 | 0 | `3fc7011a` — 469 | no |
| Copter-4.7.2 | `fb773567` | 586 | 586 | — | yes |
| Copter-4.7.3 | `d9c5097c` | 588 | 588 | — | yes |
| Plane-4.4.4 | `16b78382` | 143 | 143 | — | yes |
| Plane-4.5.7 | `0358a9c2` | 180 | 180 | — | yes |
| Plane-4.6.3 | `3fc7011a` | 225 | 225 | — | yes |
| Plane-4.7.2 | `fb773567` | 285 | 285 | — | yes |
| Plane-4.7.3 | `d9c5097c` | 286 | 286 | — | yes |
| Rover-4.4.0 | `9279df61` | 140 | 140 | — | yes |
| Rover-4.5.7 | `52bed8d5` | 177 | 177 | — | yes |
| Rover-4.6.3 | `3fc7011a` | 224 | 224 | — | yes |
| Rover-4.7.2 | `fb773567` | 282 | 282 | — | yes |
| Rover-4.7.3 | `d9c5097c` | 283 | 283 | — | yes |

## Snapshot of the study, 6 November 2026

| Release | Tag commit | .apj files | From the tag commit | Other commits | Consistent |
|---|---|---|---|---|---|
| Copter-4.4.4 | `db53a28f` | 304 | 304 | — | yes |
| Copter-4.5.7 | `2a3dc4b7` | 371 | 371 | — | yes |
| Copter-4.6.3 | `92b0cd78` | 469 | 0 | `3fc7011a` — 469 | no |
| Copter-4.7.2 | `fb773567` | 586 | 586 | — | yes |
| Plane-4.4.4 | `16b78382` | 143 | 143 | — | yes |
| Plane-4.5.7 | `0358a9c2` | 180 | 180 | — | yes |
| Plane-4.6.3 | `3fc7011a` | 225 | 225 | — | yes |
| Plane-4.7.2 | `fb773567` | 285 | 285 | — | yes |
| Rover-4.4.0 | `9279df61` | 140 | 140 | — | yes |
| Rover-4.5.7 | `52bed8d5` | 177 | 177 | — | yes |
| Rover-4.6.3 | `3fc7011a` | 224 | 224 | — | yes |
| Rover-4.7.2 | `fb773567` | 282 | 282 | — | yes |

**Summary.** In both snapshots, of the 12 releases of the study only Copter-4.6.3 diverges from its
tag: the tag points to the re-release commit `92b0cd78` of 20 November 2025, while all 469 `.apj`
files were built from `3fc7011a`; the archive holds only SITL builds from `92b0cd78`. Plane and Rover
4.6.3 are consistent: their tags point to `3fc7011a`. Release 4.7.3, which came out after the study
snapshot, is consistent with its tags for all three vehicles. The divergence was reported to the
developers: [ArduPilot/ardupilot#35526](https://github.com/ArduPilot/ardupilot/issues/35526).
