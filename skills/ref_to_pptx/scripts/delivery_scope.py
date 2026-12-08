"""Keep the requested full-deck roster separate from a mutable working plan."""
import argparse
from pathlib import Path
from project_state import read, save, sha


def validate(value):
    ids = value.get('page_ids')
    if value.get('schema') != 1 or not isinstance(ids, list) or not ids:
        raise ValueError('Scope needs schema 1 and ordered page_ids')
    if any(not isinstance(x, str) or not x.strip() for x in ids) or len(ids) != len(set(ids)):
        raise ValueError('Scope page IDs must be nonempty and unique')
    if not isinstance(value.get('basis'), str) or not value['basis'].strip():
        raise ValueError('Record the user request or delegated planning decision establishing scope')
    return value


def roster(value, pages):
    validate(value)
    actual = [p['id'] for p in pages]
    if value['page_ids'] != actual:
        raise ValueError('Full delivery scope differs from working pages: expected '
                         + repr(value['page_ids']) + '; got ' + repr(actual))


def check(root, build=None):
    root = Path(root)
    build = build or read(root / 'build.json')
    path = root / 'delivery-scope.json'
    if not build.get('scope_sha256'):
        return {'status': 'legacy-scope-not-bound'}
    if not path.exists() or sha(path) != build['scope_sha256']:
        raise ValueError('Delivery scope changed or is missing; record an explicit scope amendment')
    value = read(path)
    roster(value, build['pages'])
    return {'status': 'passed', 'page_ids': value['page_ids'], 'scope_sha256': sha(path)}


def bind(root, value, basis=None):
    """Bind a first contract, or explicitly amend it after a real scope decision."""
    root = Path(root)
    build = read(root / 'build.json')
    value = dict(validate(value))
    roster(value, build['pages'])
    path = root / 'delivery-scope.json'
    if path.exists():
        if not basis or not basis.strip():
            raise ValueError('An existing scope needs the actual amendment basis; do not reset it for a subset')
        old = read(path)
        value['history'] = old.get('history', []) + [
            {'page_ids': old['page_ids'], 'basis': old['basis'], 'amendment_basis': basis}]
    save(path, value)
    build['scope_sha256'] = sha(path)
    save(root / 'build.json', build)
    return check(root)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['create', 'bind', 'check'])
    p.add_argument('--out', type=Path)
    p.add_argument('--plan', type=Path)
    p.add_argument('--file', type=Path)
    p.add_argument('--basis')
    a = p.parse_args()
    if a.action == 'create':
        if not a.plan or not a.file or not a.basis:
            p.error('create needs --plan, --file and --basis')
        if a.file.exists():
            raise ValueError('Do not overwrite an existing delivery scope')
        value = validate({'schema': 1, 'page_ids': [s['id'] for s in read(a.plan)['slides']], 'basis': a.basis})
        save(a.file, value)
        print('Saved full delivery roster:', len(value['page_ids']))
    elif a.action == 'bind':
        if not a.out or not a.file:
            p.error('bind needs --out and --file')
        print(bind(a.out, read(a.file), a.basis))
    else:
        if not a.out:
            p.error('check needs --out')
        print(check(a.out))
