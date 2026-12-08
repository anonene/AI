"""Fingerprint the installed instructions and the scripts that run their gates."""

import argparse
import hashlib
import json
from pathlib import Path

from project_state import digest


VERSION_SCHEMA = 1
SKILL_ROOT = Path(__file__).resolve().parents[1]
VERSION_INPUTS = {
    'references': {'.md', '.json'},
    'scripts': {'.py', '.js', '.cjs', '.mjs'},
}


def current_version(root=None):
    """Return the fingerprint and its component hashes, independent of installation path."""
    root = Path(root).resolve() if root is not None else SKILL_ROOT
    entrypoint = root / 'SKILL.md'
    if not entrypoint.is_file() or any(not (root / name).is_dir() for name in VERSION_INPUTS):
        raise ValueError(f'Expected the full ref-to-pptx Skill at {root}. Run the stage from the installed Skill.')

    paths = [entrypoint]
    for folder, suffixes in VERSION_INPUTS.items():
        paths.extend(path for path in (root / folder).iterdir()
                     if path.is_file() and path.suffix in suffixes and not path.name.startswith('test_'))

    # A checkout can use CRLF while an installed copy of the same release uses LF.
    files = {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
        for path in sorted(paths, key=lambda path: path.relative_to(root).as_posix())
    }
    proof = {'schema': VERSION_SCHEMA, 'files': files}
    return {**proof, 'sha256': digest(proof)}


def require_version(recorded, *, current=None, label='review'):
    """Require an explicitly versioned approval from these instructions and scripts."""
    expected = current if current is not None else current_version()
    if isinstance(recorded, dict):
        matches = recorded == expected
    else:
        matches = isinstance(recorded, str) and recorded == expected['sha256']
    if matches:
        return expected

    old = recorded.get('sha256') if isinstance(recorded, dict) else recorded
    if not isinstance(old, str) or len(old) != 64 or any(char not in '0123456789abcdef' for char in old):
        old = 'unrecorded'
    raise ValueError(f'The {label} uses workflow version {old}. The current version is {expected["sha256"]}. '
                     'Keep existing work and rerun this stage review with the current installed Skill.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, help='Inspect this complete Skill directory instead of the running one.')
    args = parser.parse_args()
    try:
        print(json.dumps(current_version(args.root), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
