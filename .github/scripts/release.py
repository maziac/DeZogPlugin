"""Version handling for the GitHub action. The rules are described in Readme.md, section 'Versions and releases'.

Usage:
    release.py plan source|cspect <branch> <cspect version> <releases.json>
        source: Build the checked out branch. Release it if the version in AssemblyInfo.cs is new.
        cspect: Rebuild the last release if there is a newer CSpect.
        Prints the lines for GITHUB_OUTPUT.
        releases.json is the answer of the GitHub API for the releases.
    release.py prepare <directory> <version> <cspect version>
        Writes a new version into the sources of the last release (for the rebuild).
    release.py notes <directory> <version> <cspect version>
        Prints the release notes: the section of the version in Changelog.md.
"""
import json
import os
import re
import sys

ASSEMBLY_INFO = "Properties/AssemblyInfo.cs"
PROJECT = "DeZogPlugin.csproj"
CHANGELOG = "Changelog.md"

VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:-(?:(dev)|rc(\d+)))?")
ASSEMBLY_VERSION = re.compile(r'^(\[assembly: AssemblyVersion\(")([\d.]+)(\.\*"\)\])', re.MULTILINE)
FULL_VERSION = re.compile(r'^(\[assembly: AssemblyInformationalVersion\(")([^"]+)("\)\])', re.MULTILINE)
CSPECT_VERSION = re.compile(r"(<CSpectVersion [^>]*>)([\d.]+)(</CSpectVersion>)")

# Is stored (invisible) in the release notes to find out the CSpect version of a release.
MARKER = "<!-- built-against-cspect: {} -->"
MARKER_REGEX = re.compile(r"<!-- built-against-cspect: ([\d.]+) -->")

STABLE = 1000000


def parse(version):
    """Returns a sortable tuple: 3.1.0-dev < 3.1.0-rc1 < 3.1.0. None if it is not a valid version."""
    match = VERSION.fullmatch(version)
    if not match:
        return None
    major, minor, patch, dev, rc = match.groups()
    return int(major), int(minor), int(patch), 0 if dev else int(rc) if rc else STABLE


def is_stable(key):
    return key[3] == STABLE


def released_versions(releases):
    """Returns a dictionary: parsed version -> CSpect version (or None if unknown)."""
    result = {}
    for release in releases:
        key = parse(release["tag_name"].removeprefix("v"))
        if key:
            marker = MARKER_REGEX.search(release["body"] or "")
            result[key] = marker.group(1) if marker else None
    return result


def plan_source(version, branch, releases):
    """The version decides if it is released: -dev: never, -rc<n>: as pre-release, otherwise: normal."""
    key = parse(version)
    released = released_versions(releases)
    result = {"version": version, "build": True, "release": False, "prerelease": not is_stable(key),
              "latest": False, "base": ""}
    if version.endswith("-dev"):
        return result
    # A maintenance branch, e.g. release/3.0, may release a lower version than main
    others = released
    if branch.startswith("release/"):
        if branch != f"release/{key[0]}.{key[1]}":
            sys.exit(f"Version {version} does not belong to branch {branch}.")
        others = [k for k in released if k[:2] == key[:2]]
    result["release"] = key > max(others, default=(0,))
    result["latest"] = result["release"] and is_stable(key) and \
        key > max(filter(is_stable, released), default=(0,))
    return result


def plan_cspect(cspect, releases):
    """Rebuilds the last (stable) release with an incremented 3rd number."""
    released = released_versions(releases)
    last = max(filter(is_stable, released), default=None)
    result = {"version": "", "build": False, "release": False, "prerelease": False, "latest": False, "base": ""}
    if last and released[last] and parse_cspect(cspect) > parse_cspect(released[last]):
        major, minor, patch, _ = last
        result.update(version=f"{major}.{minor}.{patch + 1}", build=True, release=True, latest=True,
                      base=f"v{major}.{minor}.{patch}")
    return result


def parse_cspect(version):
    return tuple(int(x) for x in version.split("."))


def read(*path):
    with open(os.path.join(*path), encoding="utf-8", newline="") as file:
        return file.read()


def write(text, *path):
    with open(os.path.join(*path), "w", encoding="utf-8", newline="") as file:
        file.write(text)


def source_version():
    text = read(ASSEMBLY_INFO)
    number = ASSEMBLY_VERSION.search(text).group(2)
    full_version = FULL_VERSION.search(text)
    version = full_version.group(2) if full_version else number     # Version 3.0.x has only the number
    if not parse(version):
        sys.exit(f"{ASSEMBLY_INFO}: '{version}' is not allowed. Use e.g. 3.1.0-dev, 3.1.0-rc1 or 3.1.0.")
    if number != version.split("-")[0]:
        sys.exit(f"{ASSEMBLY_INFO}: AssemblyVersion ({number}) and AssemblyInformationalVersion ({version}) differ.")
    return version


def plan(mode, branch, cspect, releases_file):
    releases = json.loads(read(releases_file))
    if mode == "cspect":
        result = plan_cspect(cspect, releases)
    else:
        version = source_version()
        result = plan_source(version, branch, releases)
        if result["release"]:
            notes(".", version, cspect)     # Exits if the changelog has no entry
        elif not version.endswith("-dev"):
            print(f"::warning::Version {version} is not higher than the released versions. "
                  "No release is created.", file=sys.stderr)
    for key, value in result.items():
        print(f"{key}={str(value).lower()}")


def prepare(directory, version, cspect):
    text = ASSEMBLY_VERSION.sub(rf"\g<1>{version}\g<3>", read(directory, ASSEMBLY_INFO))
    write(FULL_VERSION.sub(rf"\g<1>{version}\g<3>", text), directory, ASSEMBLY_INFO)
    write(CSPECT_VERSION.sub(rf"\g<1>{cspect}\g<3>", read(directory, PROJECT)), directory, PROJECT)
    entry = f"## {version}\n- New build for CSpect {cspect}. No other changes.\n\n"
    write(re.sub(r"^(?=## )", entry, read(directory, CHANGELOG), count=1, flags=re.MULTILINE), directory, CHANGELOG)


def notes(directory, version, cspect):
    changelog = read(directory, CHANGELOG).replace("\r\n", "\n")
    # A release candidate may use the section of the final version
    for title in (version, version.split("-")[0]):
        section = re.search(rf"^## {re.escape(title)}[ \t]*\n(.*?)(?=^## |\Z)", changelog, re.MULTILINE | re.DOTALL)
        if section and section.group(1).strip():
            return f"Built against CSpect {cspect}.\n\n{section.group(1).strip()}\n\n{MARKER.format(cspect)}"
    sys.exit(f"{CHANGELOG} has no section '## {version}'.")


if __name__ == "__main__":
    command, args = (sys.argv[1:2] or [""])[0], sys.argv[2:]
    if command == "plan" and len(args) == 4 and args[0] in ("source", "cspect"):
        plan(*args)
    elif command == "prepare" and len(args) == 3:
        prepare(*args)
    elif command == "notes" and len(args) == 3:
        print(notes(*args))
    else:
        sys.exit(__doc__)
