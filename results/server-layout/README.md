# The full directory layout of the build server

Run [42290481338](https://github.com/alexqzm/ardupilot-repro/actions/runs/42290481338) of the
`rebuild` workflow (6 November 2026, commit `cadd1de`): groups Copter-4.4.4 and Plane-4.4.4 of the
plan `study-2026-11`, board SPRacingH7, 2 builds. All three directories are those visible in the
official image of this board:

- source tree: `/mnt/volume_nyc3_01/autotest/APM/APM`;
- build directory: `/home/autotest/build/tmp/binaries.build` (`waf configure --out`; in the image,
  `/home/autotest/build/tmp/binaries.build/SPRacingH7`);
- toolchain: `/home/autotest/arm-gcc/gcc-arm-none-eabi-10-2020-q4-major`.

Everything else is as in the main run: GitHub Actions, `ubuntu-24.04`, Python 3.10.22 with zlib 1.3
(the 4.4 line is built with Python 3.10), the same toolchain archive with its SHA-256 check.

**Result:** both `.apj` files matched the official ones bit for bit (SHA-256 `a5832bd0…` for Copter
and `61863558…` for Plane). With the documented build in `build/` inside the tree this board does
not match the official firmware: its whole firmware runs from external flash, and the loadable
`.text` section of the official image holds debug data of the ChibiOS startup and board objects
with the build directory, the toolchain directories and paths to the tree relative to the build
directory. Which linker rule puts them there has not been established, and which of the three
directories the match needs was not tested; the match with all three in place shows that nothing
else differs.
