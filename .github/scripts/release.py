"""Determines the plugin version and if a new release is required.

Usage:
    release.py <cspect version> <releases.json> <notes.md>

- The version in AssemblyInfo.cs is higher than all releases: release this version.
- There is a newer CSpect than the one of the last release: release the last version with an
  incremented 3rd number, e.g. 3.0.0 -> 3.0.1.
- Otherwise: no release.

Prints "version=..." and "release=true|false" for GITHUB_OUTPUT, writes the version into
AssemblyInfo.cs (only in the checked out files) and the release notes into notes.md.
releases.json is the answer of the GitHub API for the releases.
"""
import json
import re
import sys

ASSEMBLY_INFO = "Properties/AssemblyInfo.cs"
CHANGELOG = "Changelog.md"
ASSEMBLY_VERSION = re.compile(r'^(\[assembly: AssemblyVersion\(")(\d+\.\d+\.\d+)', re.MULTILINE)

# Is stored (invisible) in the release notes to find out the CSpect version of a release.
MARKER = "<!-- built-against-cspect: {} -->"
MARKER_REGEX = re.compile(r"<!-- built-against-cspect: ([\d.]+) -->")


def to_tuple(version):
    return tuple(int(x) for x in version.split("."))


def plan(source, cspect, releases):
    """Returns (version, release required)."""
    released = {}
    for release in releases:
        match = re.fullmatch(r"v(\d+\.\d+\.\d+)", release["tag_name"])
        if match:
            marker = MARKER_REGEX.search(release["body"] or "")
            released[to_tuple(match.group(1))] = marker.group(1) if marker else None

    last = max(released, default=(0, 0, 0))
    if to_tuple(source) > last:
        return source, True
    last_cspect = released[last]
    if last_cspect and to_tuple(cspect) > to_tuple(last_cspect):
        return f"{last[0]}.{last[1]}.{last[2] + 1}", True
    return source, False


def release_notes(source, version, cspect, changelog):
    text = f"Built against CSpect {cspect}.\n\n"
    if version == source:
        section = re.search(rf"^## {re.escape(source)}\s*\n(.*?)(?=^## |\Z)", changelog,
                            re.MULTILINE | re.DOTALL)
        if not section:
            sys.exit(f"{CHANGELOG} has no section '## {source}'.")
        text += section.group(1).strip() + "\n\n"
    else:
        text += "New build because of the new CSpect version.\n\n"
    return text + MARKER.format(cspect) + "\n"


def main(cspect, releases_file, notes_file):
    with open(ASSEMBLY_INFO, encoding="utf-8", newline="") as file:
        assembly_info = file.read()
    with open(CHANGELOG, encoding="utf-8") as file:
        changelog = file.read()
    with open(releases_file, encoding="utf-8") as file:
        releases = json.load(file)

    source = ASSEMBLY_VERSION.search(assembly_info).group(2)
    version, release = plan(source, cspect, releases)
    if release:
        with open(notes_file, "w", encoding="utf-8", newline="\n") as file:
            file.write(release_notes(source, version, cspect, changelog))
        with open(ASSEMBLY_INFO, "w", encoding="utf-8", newline="") as file:
            file.write(ASSEMBLY_VERSION.sub(rf"\g<1>{version}", assembly_info))
    print(f"version={version}")
    print(f"release={str(release).lower()}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
