#!/usr/bin/env python3
"""Reuse a compatible local PPT Master or install the verified official fallback."""

import argparse
import hashlib
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
import zlib
from pathlib import Path, PurePosixPath
from uuid import uuid4

from ppt_master_runtime import DEFAULT_DESTINATION, RECOVERY_DESTINATION, SKILL, inspect_ppt_master, resolve_ppt_master

DOWNLOAD_ERRORS = (OSError, EOFError, http.client.HTTPException, RuntimeError, ValueError, zipfile.BadZipFile, zlib.error)


def report(message):
    print(message, file=sys.stderr, flush=True)


def validate_archive(archive, prefix, lock):
    with zipfile.ZipFile(archive) as source:
        try:
            entry = source.read(prefix + "SKILL.md")
        except KeyError as error:
            raise ValueError("The archive does not include the pinned PPT Master skill.") from error
        digest = hashlib.sha256(entry.replace(b"\r\n", b"\n")).hexdigest()
        if digest != lock["skill_md_sha256"]:
            raise ValueError("Pinned PPT Master source identity does not match.")
        invalid = source.testzip()
        if invalid:
            raise ValueError(f"Corrupt archive entry: {invalid}")


def fetch_archive(archive, prefix, lock):
    if archive.is_file():
        try:
            validate_archive(archive, prefix, lock)
            return
        except DOWNLOAD_ERRORS:
            report(f"The cached PPT Master archive is invalid. Downloading a verified replacement for {archive.name}.")

    url = "https://codeload.github.com/hugohe3/ppt-master/zip/" + lock["commit"]
    for attempt in (1, 2):
        report(f"Downloading official PPT Master {lock['version']} ({attempt}/2)...")
        partial = archive.with_name(f".{archive.name}-{uuid4().hex}.part")
        created = False
        try:
            with urllib.request.urlopen(url, timeout=90) as response, partial.open("xb") as output:
                created = True
                shutil.copyfileobj(response, output, length=1024 * 1024)
            validate_archive(partial, prefix, lock)
        except DOWNLOAD_ERRORS as error:
            if created:
                try:
                    partial.unlink(missing_ok=True)
                except OSError as cleanup_error:
                    report(f"Could not remove the incomplete download {partial}. {cleanup_error}")
            if attempt == 2:
                raise RuntimeError(f"Could not download a valid PPT Master archive. Retry, or download {url} to {archive}. {error}") from error
            report(f"Download did not complete successfully. {error}")
            continue
        partial.replace(archive)
        return


def extract_skill(archive, prefix, stage):
    with zipfile.ZipFile(archive) as source:
        for entry in source.infolist():
            if not entry.filename.startswith(prefix) or entry.is_dir():
                continue
            relative = PurePosixPath(entry.filename[len(prefix):])
            if relative.is_absolute() or ".." in relative.parts or any("\\" in part or ":" in part for part in relative.parts):
                raise ValueError(f"Unexpected archive path: {entry.filename}")
            target = stage.joinpath(*relative.parts).resolve()
            if not target.is_relative_to(stage):
                raise ValueError(f"Archive path leaves the staging directory: {entry.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(entry) as contents, target.open("xb") as output:
                shutil.copyfileobj(contents, output)


def verify_skill(path):
    version = inspect_ppt_master(path)
    result = subprocess.run([sys.executable, str(path / "scripts/attribution_guard.py")], stdout=sys.stderr)
    if result.returncode:
        raise RuntimeError(f"PPT Master {version} at {path} failed the official attribution check.")
    return version


def is_occupied(path):
    return path.is_symlink() or (path.exists() and (not path.is_dir() or any(path.iterdir())))


def install_fallback(dest, lock):
    if is_occupied(dest):
        raise RuntimeError(f"PPT Master install destination is occupied: {dest}. Choose an empty directory with --dest.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    archive = dest.parent / f"ppt-master-{lock['commit']}.zip"
    prefix = f"ppt-master-{lock['commit']}/{lock['skill_subpath']}/"
    fetch_archive(archive, prefix, lock)

    stage = Path(tempfile.mkdtemp(prefix=f".{dest.name}-staging-", dir=dest.parent))
    extract_skill(archive, prefix, stage)
    version = verify_skill(stage)
    if version != lock["version"]:
        raise RuntimeError(f"Expected fallback PPT Master {lock['version']}; found {version}.")

    empty = None
    if dest.exists() and not is_occupied(dest):
        # Windows cannot rename a staged directory over an existing directory.
        empty = dest.with_name(f".{dest.name}-empty-{uuid4().hex}")
        dest.rename(empty)
    try:
        stage.rename(dest)
    except OSError:
        if empty is not None and not dest.exists():
            empty.rename(dest)
        # Another installer may have finished first. Reuse its verified result.
        if dest.exists():
            return {"ppt_master": str(dest), "version": verify_skill(dest)}
        raise
    return {"ppt_master": str(dest), "version": version, "commit": lock["commit"]}


def setup_master(dest, explicit):
    if explicit is not None or os.environ.get("PPT_MASTER_SKILL_DIR"):
        master = resolve_ppt_master(explicit)
        return {"ppt_master": str(master), "version": verify_skill(master)}
    if dest == DEFAULT_DESTINATION:
        try:
            master = resolve_ppt_master()
        except RuntimeError:
            if is_occupied(dest):
                report(f"Keeping the existing directory {dest}. Installing a complete copy in {RECOVERY_DESTINATION}.")
                dest = RECOVERY_DESTINATION
        else:
            return {"ppt_master": str(master), "version": verify_skill(master)}
    elif is_occupied(dest):
        master = resolve_ppt_master(dest)
        return {"ppt_master": str(master), "version": verify_skill(master)}

    lock = json.loads((SKILL / "references/dependency-lock.json").read_text(encoding="utf-8"))["ppt_master"]
    return install_fallback(dest, lock)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=DEFAULT_DESTINATION, help="Fallback installation folder")
    parser.add_argument("--ppt-master", type=Path, help="Use this complete installed PPT Master skill")
    args = parser.parse_args()
    # Resolve the parent alone so an occupied destination symlink is left in place.
    requested = args.dest.expanduser().absolute()
    dest = requested.parent.resolve() / requested.name
    try:
        result = setup_master(dest, args.ppt_master)
    except DOWNLOAD_ERRORS as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
