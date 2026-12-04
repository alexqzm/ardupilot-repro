# Source paths of the build server

Run [42287280730](https://github.com/alexqzm/ardupilot-repro/actions/runs/42287280730) of the
`rebuild` workflow (6 November 2026, commit `fd5b9f7`): the Copter, Plane and Rover 4.5.7 and 4.6.3
groups of the plan `study-2026-11`, boards Pixhawk6X and CubeOrangePlus, 12 builds. It differs from
the main run in two conditions:

- the source tree is in `/mnt/volume_nyc3_01/autotest/APM/APM`, the tree root from the paths
  embedded in the official images;
- the build directory `/tmp/aprepro-out` is outside the tree (`waf configure --out`), as with
  `Tools/scripts/build_binaries.py`, which builds the official firmware.

Everything else is as in the main run: GitHub Actions, `ubuntu-24.04`, Python 3.11.18 with zlib
1.3, toolchain gcc-arm-none-eabi-10-2020-q4-major.

**Result:** all 12 `.apj` files matched the official ones bit for bit. In nine cases (Pixhawk6X in
all six groups, CubeOrangePlus in the three 4.6.3 groups) the official image contains absolute
source paths of lwIP, 24 and 26 strings respectively; the rebuilt image now contains the same
strings. CubeOrangePlus in the 4.5.7 groups contains no such paths and matches in both runs; it is
the control.

**Local check before the run** (6 November 2026, Python 3.11.15 with classic zlib 1.3.2, Copter
4.5.7, Pixhawk6X). With the tree in the same directory `/mnt/volume_nyc3_01/autotest/APM/APM` but
the build in `build/` inside the tree, the `.apj` was the same as in the main CI run (SHA-256
`a0d177de…`): the source paths in the image stayed relative (`../../modules/lwip/…`). With the build
directory outside the tree the paths became absolute, and the `.apj` matched the official one
(SHA-256 `4a4415f9…`). So what matters is not the location of the tree by itself, but which paths
waf passes to the compiler: relative ones if the tree and the build directory have a common ancestor
below the root, absolute ones if their only common ancestor is `/` (`waflib/Node.py`,
`path_from`).
