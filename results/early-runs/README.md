# Early runs of the plan study-2026-11

The `results-all` artifacts of the four early runs of the plan `study-2026-11` in GitHub Actions,
JSON files without binaries, as the `rebuild` workflow uploaded them. Each directory is named after
the run id; `RUN.json` holds the commit of the tool, the creation time and the conclusion of the run
according to the GitHub API (written by the `evidence` workflow, which also downloads the
artifacts). The files are kept as uploaded, so the error messages inside them are in Russian, the
language of the tool's output at the time.

| Run | Tool commit | Groups | Results |
|---|---|---|---|
| 42276130906 | `3c1000c` | all 13 (Plane-4.7.2 with one result) | 141 |
| 42277928415 | `35b26f8` | Copter-4.4.4, Plane-4.4.4, Plane-4.7.2, Rover-4.4.0 | 48 |
| 42284373594 | `50effb8` | Copter-4.4.4, Plane-4.4.4 | 24 |
| 42290492511 | `cadd1de` | all 13 | 152 |

The runs built the same boards as the main run 42298809011 (`26d9bdc`) while bugs of the tool were
being fixed (see `docs/methodology.md`, section "Runs"). They are not part of the summary; they
were used to check that builds repeat, by comparing their `.apj` digests with the main run in
`results/repeats/` (`ci/collect_repeats.py`).

The results of a run are in `<run>/study-2026-11/`. Until commit `cadd1de` the workflow uploaded
the whole `results/` directory of the checkout, so the artifacts of the first three runs also
contain `zlib-ng/`, a copy of the result of the zlib-ng variant that had been committed to the
repository before these runs (`results/zlib-ng/`). It is not a result of the run, and the
comparison ignores it.
