"""Find a compatible PPT Master without requiring an exact package hash."""

import os
import re
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
MINIMUM_VERSION = (6, 9, 0)
VERSION_PATTERN = re.compile(
    r"(?P<release>\d+\.\d+\.\d+)(?:-(?P<prerelease>[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*))?"
    r"(?:\+[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)?",
    re.ASCII,
)
DEFAULT_DESTINATION = SKILL / "vendor" / "ppt-master"
RECOVERY_DESTINATION = DEFAULT_DESTINATION.with_name("ppt-master-recovered")
REQUIRED_FILES = (
    "SKILL.md",
    "LICENSE",
    "SPONSORS.md",
    "SPONSORS_CN.md",
    "scripts/attribution_guard.py",
    "scripts/svg_quality_checker.py",
    "scripts/svg_to_pptx.py",
)


def inspect_ppt_master(path):
    """Return the installed version or explain why this directory cannot be used."""
    path = Path(path)
    if not path.is_dir():
        raise RuntimeError(f"PPT Master directory does not exist: {path}")
    missing = [relative for relative in REQUIRED_FILES if not (path / relative).is_file()]
    if missing:
        raise RuntimeError(f"Incomplete PPT Master skill at {path}. Missing {', '.join(missing)}.")

    skill_path = path / "SKILL.md"
    try:
        with skill_path.open(encoding="utf-8") as skill_file:
            frontmatter = []
            if skill_file.readline().strip() == "---":
                for line in skill_file:
                    if line.rstrip() == "---":
                        break
                    frontmatter.append(line)
                else:
                    frontmatter.clear()
    except UnicodeError as error:
        raise RuntimeError(f"Could not read the PPT Master version from {skill_path}.") from error
    header = "".join(frontmatter)
    metadata = re.search(r"(?m)^metadata:[ \t]*\n((?:[ \t]+[^\n]*\n)+)", header)
    versions = re.findall(r"(?m)^[ \t]+version:[ \t]*([^\n]+)", metadata[1]) if metadata else []
    version = versions[0].strip().strip("\"'") if len(versions) == 1 else ""
    if not VERSION_PATTERN.fullmatch(version):
        raise RuntimeError(f"Expected a PPT Master version in {skill_path}. Found {version or 'none'}.")
    if version_key(version) < (MINIMUM_VERSION, True, ()):
        minimum = ".".join(map(str, MINIMUM_VERSION))
        raise RuntimeError(f"PPT Master {version} at {path} is too old. Use version {minimum} or later.")
    return version


def version_key(version):
    match = VERSION_PATTERN.fullmatch(version)
    release = tuple(map(int, match["release"].split(".")))
    prerelease = match["prerelease"]
    identifiers = tuple(
        (0, int(value)) if value.isdecimal() else (1, value)
        for value in prerelease.split(".")
    ) if prerelease else ()
    return release, prerelease is None, identifiers


def resolve_ppt_master(explicit=None):
    """Honor a chosen path, otherwise use the newest compatible local installation."""
    configured = explicit if explicit is not None else os.environ.get("PPT_MASTER_SKILL_DIR")
    if configured:
        path = Path(configured).expanduser().resolve()
        inspect_ppt_master(path)
        return path

    home = Path.home()
    candidates = (
        DEFAULT_DESTINATION,
        RECOVERY_DESTINATION,
        Path.cwd() / ".agents" / "skills" / "ppt-master",
        home / ".agents" / "skills" / "ppt-master",
        home / ".codex" / "skills" / "ppt-master",
        home / ".claude" / "skills" / "ppt-master",
    )
    compatible = []
    problems = []
    for candidate in candidates:
        if not candidate.exists():
            continue
        try:
            path = candidate.resolve()
            compatible.append((version_key(inspect_ppt_master(path)), path))
        except (OSError, RuntimeError) as error:
            problems.append(str(error))
    if compatible:
        return max(compatible, key=lambda item: item[0])[1]

    details = "\n".join(dict.fromkeys(problems))
    minimum = ".".join(map(str, MINIMUM_VERSION))
    message = f"No compatible PPT Master found. Run scripts/setup.py or pass --ppt-master to a complete official skill directory (version {minimum} or later)."
    raise RuntimeError(f"{message}\n{details}".rstrip())
