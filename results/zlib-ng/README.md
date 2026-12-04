# Sensitivity to the zlib implementation

Local run of 6 November 2026: group Copter-4.7.2 of the plan `study-2026-11`, board CubeOrange,
built by Python 3.11.18 linked with zlib-ng (`zlib.ZLIB_RUNTIME_VERSION` = `1.3.1.zlib-ng`) on a
two-core machine. Same commit, same toolchain, clean build.

Result `not-reproducible`: the image is 112 bytes longer than the official one, with 1,388
differing regions and 214,798 differing bytes. The diagnosis by ELF (`diagnosis`): only the five
ROMFS blocks differ in size, and their decompressed content equals the official one; the cause is
`romfs-compression`.

The same build by an interpreter with classic zlib 1.3.2 gave an `.apj` bit-identical to the
official one; in the main run in GitHub Actions this board is rebuilt from scratch.
