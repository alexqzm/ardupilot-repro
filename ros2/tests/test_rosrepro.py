import gzip
import itertools
import shutil
import subprocess

import pytest

from rosrepro import apt, archive, debver

CASES = [  # (a, b, знак a ? b), как dpkg --compare-versions
    ("1.0", "1.0", 0), ("1.0", "1.0.1", -1), ("1.0~rc1", "1.0", -1), ("1.0-1", "1.0-2", -1),
    ("2:1.0", "1:9.9", 1), ("1.0a", "1.0", 1), ("1.0+b1", "1.0", 1), ("1.0~~", "1.0~", -1),
    ("28.1.10-1", "28.1.9-1", 1), ("0.10.0-1", "0.9.9-3", 1), ("1.01", "1.1", 0), ("1.0-1", "1.0", 1),
    ("4.2.0-2noble.20250101.010101", "4.2.0-2noble.20250102.000000", -1),
]


@pytest.mark.parametrize("a,b,sign", CASES)
def test_compare(a, b, sign):
    assert debver.compare(a, b) == sign
    assert debver.compare(b, a) == -sign


@pytest.mark.skipif(shutil.which("dpkg") is None, reason="нет dpkg")
def test_compare_matches_dpkg():
    vs = ["1.0", "1.0~rc1", "1.0-1", "1.0+b1", "1:0.5", "1.0a", "1.0.0", "0.9-10", "2.0~beta2-1", "a1"]
    for a, b in itertools.product(vs, vs):
        lt = subprocess.run(["dpkg", "--compare-versions", a, "lt", b]).returncode == 0
        eq = subprocess.run(["dpkg", "--compare-versions", a, "eq", b]).returncode == 0
        assert debver.compare(a, b) == (-1 if lt else 0 if eq else 1), (a, b)


def test_split_ros():
    assert debver.split_ros("28.1.10-1noble.20251110.123456", "noble") == ("28.1.10-1", "20251110.123456")
    assert debver.split_ros("28.1.10-1", "noble") == (None, None)
    assert debver.split_ros("1.0-1jammy.20250101.000000", "noble") == (None, None)


INRELEASE = """-----BEGIN PGP SIGNED MESSAGE-----
Hash: SHA512

Origin: ROS
Codename: noble
Date: Mon, 16 Nov 2026 09:00:00 UTC
Architectures: amd64 arm64 source
SHA256:
 aaaa 123 main/binary-amd64/Packages.gz
 bbbb 456 main/binary-arm64/Packages.gz
-----BEGIN PGP SIGNATURE-----

iQIz...
-----END PGP SIGNATURE-----
"""


def test_inrelease():
    f = apt.inrelease(INRELEASE)
    assert f["Codename"] == "noble" and f["Date"].startswith("Mon, 16 Nov 2026")
    assert f["SHA256"]["main/binary-arm64/Packages.gz"] == (456, "bbbb")
    assert "Hash" not in f


PACKAGES = """Package: ros-jazzy-rclcpp
Version: 28.1.10-1noble.20251110.123456
Architecture: amd64
Description: The ROS client library
 in C++.
SHA256: 11
Size: 10
Filename: pool/main/r/ros-jazzy-rclcpp/x.deb

Package: ros-jazzy-rclcpp-dbgsym
Version: 28.1.10-1noble.20251110.123456
Architecture: amd64
SHA256: 22

Package: ros-kilted-rclcpp
Version: 29.0.0-1noble.20251110.123456
Architecture: amd64
SHA256: 33

Package: ros-jazzy-extra-pkg
Version: 0.1.0-1noble.20240101.000000
Architecture: amd64
SHA256: 44
"""


def test_stanzas_and_index(tmp_path):
    p = tmp_path / "Packages.gz"
    p.write_bytes(gzip.compress(PACKAGES.encode()))
    st = apt.read_packages(str(p))
    assert len(st) == 4 and st[0]["Description"] == "The ROS client library\nin C++."
    idx, dbgsym = archive.index(st, "jazzy")
    assert sorted(idx) == ["ros-jazzy-extra-pkg", "ros-jazzy-rclcpp"] and dbgsym == 1


DIST = {"repositories": {
    "rclcpp": {"release": {"packages": ["rclcpp", "rclcpp_action"], "url": "https://x/rclcpp-release.git",
                           "tags": {"release": "release/jazzy/{package}/{version}"}, "version": "28.1.10-1"},
               "status": "developed"},
    "unreleased": {"release": {"url": "https://x/u.git", "tags": {"release": "release/jazzy/{package}/{version}"}}},
    "geometry2": {"release": {"url": "https://x/g.git", "version": "0.36.0-1"}, "source": {}},
}}


def test_released_and_compare():
    rel = archive.released(DIST, "jazzy")
    assert [(r["package"], r["deb"]) for r in rel] == [
        ("geometry2", "ros-jazzy-geometry2"), ("rclcpp", "ros-jazzy-rclcpp"), ("rclcpp_action", "ros-jazzy-rclcpp-action")]
    assert rel[1]["release_tag"] == "release/jazzy/rclcpp/28.1.10-1"
    idx = {"ros-jazzy-rclcpp": [{"version": "28.1.10-1noble.20251110.123456", "sha256": "a"}],
           "ros-jazzy-geometry2": [{"version": "0.35.2-1noble.20250101.000000", "sha256": "b"}],
           "ros-jazzy-orphan": [{"version": "1.0.0-1noble.20240101.000000", "sha256": "c"}]}
    rows, extra = archive.compare(rel, idx, "noble")
    assert [r["category"] for r in rows] == ["older", "match", "absent"]
    assert extra == [{"deb": "ros-jazzy-orphan", "versions": ["1.0.0-1noble.20240101.000000"]}]
    assert archive.counts(rows) == {"match": 1, "older": 1, "newer": 0, "absent": 1, "unparsed": 0}


def test_coverage_files_builds():
    assert archive.coverage(["2026-01-01", "2026-02-01"], ["2026-02-01", "2026-03-01", "final"]) == {
        "tags": 2, "snapshots": 2, "both": ["2026-02-01"], "tag_only": ["2026-01-01"], "snapshot_only": ["2026-03-01"]}
    v1, v2 = "1.0-1noble.20250101.000000", "1.0-1noble.20250201.000000"
    indexes = {"snapshot:a": {"amd64": {"ros-jazzy-p": [{"version": v1, "sha256": "s1"}]}},
               "snapshot:b": {"amd64": {"ros-jazzy-p": [{"version": v1, "sha256": "s2"}]}},
               "main": {"amd64": {"ros-jazzy-p": [{"version": v2, "sha256": "s3"}]}}}
    vf = {(r["version"], r["n_files"]) for r in archive.version_files(indexes)}
    assert vf == {(v1, 2), (v2, 1)}
    sb = archive.source_builds(indexes, "noble")
    assert len(sb) == 1 and sb[0]["base"] == "1.0-1" and sb[0]["n_builds"] == 2


def test_release_tags():
    rel = archive.released(DIST, "jazzy")
    ls = {"https://x/rclcpp-release.git": {"ok": True, "refs": {
        "refs/tags/release/jazzy/rclcpp/28.1.10-1": "1",
        "refs/tags/debian/ros-jazzy-rclcpp_28.1.10-1_noble": "2",
        "refs/tags/release/jazzy/rclcpp_action/28.1.10-1": "3"}},
          "https://x/g.git": {"ok": False, "error": "not found", "refs": {}}}
    st = [r["status"] for r in archive.release_tags(rel, ls, "noble")]
    assert st == ["repo_unavailable", "ok", "no_debian_tag"]


from rosrepro import rebuilds  # noqa: E402


def test_rebuild_outcome_and_determinism():
    ok = {"status": "ok", "main": {"ours": "a", "identical": True}, "dbgsym": {"identical": True},
          "repeat": {"identical_to_run1": True}}
    assert rebuilds.outcome(ok) == "bitwise" and rebuilds.determinism(ok) == "deterministic"
    assert rebuilds.outcome({**ok, "dbgsym": {"identical": False}}) == "deb_only"
    assert rebuilds.outcome({**ok, "main": {"ours": "b", "identical": False}}) == "differs"
    assert rebuilds.outcome({"status": "build_failed"}) == "failed"
    nd = {**ok, "repeat": {"identical_to_run1": False}, "hashseed": {"run3_identical_to_run4": True}}
    assert rebuilds.determinism(nd) == "hashseed"
    assert rebuilds.determinism({**nd, "hashseed": {"run3_identical_to_run4": False}}) == "nondeterministic"


def test_differing_files_and_wilson():
    text = ("├── data.tar.zst\n│ ├── data.tar\n│ │ ├── ./opt/ros/jazzy/lib/libx.so\n"
            "│ │ ├── ./opt/ros/jazzy/include/x/msg/detail/a__description.c\n│ │ │┄ Ordering differences only\n"
            "├── control.tar.zst\n│ ├── control.tar\n│ │ ├── ./md5sums\n")
    files = rebuilds.differing_files(text)
    assert files == ["./opt/ros/jazzy/include/x/msg/detail/a__description.c", "./opt/ros/jazzy/lib/libx.so"]
    assert [rebuilds.file_class(f) for f in files] == ["generated_source", "elf"]
    lo, hi = rebuilds.wilson(46, 48)
    assert round(lo, 4) == 0.8602 and round(hi, 4) == 0.9885


def test_stratified_and_stage_readme():
    def row(deb, stratum, outcome):
        return {"deb": deb, "stratum": stratum, "outcome": outcome, "determinism": "deterministic",
                "differing_files": [], "differing_classes": [], "status": "ok", "attempts": ["x-run1"]}
    rows = [row("a", "s1", "bitwise"), row("b", "s1", "differs"), row("c", "s2", "bitwise"), row("d", "s2", "deb_only")]
    st = rebuilds.stratified(rows, {"s1": 30, "s2": 10})
    # 0.75 * 1/2 + 0.25 * 2/2; s2 has p = 1, so only s1 adds variance: 0.75^2 * (1 - 2/30) * 0.25 / 1
    assert abs(st["estimate"] - 0.625) < 1e-12
    half = 1.959963984540054 * (0.75 ** 2 * (1 - 2 / 30) * 0.25) ** 0.5
    assert abs(st["ci95_normal"][1] - (0.625 + half)) < 1e-12
    assert st["strata"]["s2"]["k"] == 2 and st["strata"]["s1"]["n"] == 2
    s = rebuilds.summary(rows)
    s["stratified"] = st
    s["hidden_inputs"] = {"H1": {"title": "t", "packages": ["b"], "evidence": "e"}}
    text = rebuilds.readme(rows, s, "x", stage=3)
    assert text.startswith("# Этап 3:") and "Стратифицированная оценка" in text and "| H1: t | 1 | b | e |" in text
