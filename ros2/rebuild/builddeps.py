"""Зависимости сборки из .dsc так же, как их берёт ферма ROS.

Повторяет get_build_depends и parse_build_depends из
ros_buildfarm/scripts/release/create_binarydeb_task_generator.py (ros-infrastructure/ros_buildfarm):
читается только первая строка поля Build-Depends, версии и архитектуры отбрасываются, записи с
профилями сборки, не подходящими к заданным, пропускаются. Первой строкой выводится apt-src,
как в задании фермы.

    python3 builddeps.py <файл .dsc> [профиль ...]
"""

import sys


def parse_build_depends(dep_str):
    dep_str = dep_str.strip()
    profiles = set()
    while dep_str.endswith(">"):
        sep = dep_str.find("<")
        profiles.update(dep_str[sep + 1:-1].split())
        dep_str = dep_str[:sep].rstrip()
    arches = set()
    if dep_str.endswith("]"):
        sep = dep_str.find("[")
        arches.update(dep_str[sep + 1:-1].split())
        dep_str = dep_str[:sep].rstrip()
    version = None
    if dep_str.endswith(")"):
        sep = dep_str.find("(")
        version = dep_str[sep + 1:-1].strip()
        dep_str = dep_str[:sep].rstrip()
    return dep_str, version, arches, profiles


def omit_by_spec(entry, spec):
    return entry[1:] in spec if entry.startswith("!") else entry not in spec


def get_build_depends(dsc_text, build_profiles=()):
    for line in dsc_text.splitlines():
        if line.startswith("Build-Depends:"):
            deps = set()
            for dep_str in line[15:].split(","):
                name, _, _, profs = parse_build_depends(dep_str)
                if any(omit_by_spec(p, build_profiles) for p in profs):
                    continue
                deps.add(name)
            return deps
    raise SystemExit("в .dsc нет поля Build-Depends")


def main(argv):
    with open(argv[1], encoding="utf-8") as f:
        text = f.read()
    print("\n".join(["apt-src"] + sorted(get_build_depends(text, set(argv[2:])))))


if __name__ == "__main__":
    main(sys.argv)
