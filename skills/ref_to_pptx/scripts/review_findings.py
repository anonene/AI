"""Keep known visual defects open until a changed render is inspected or the user changes the requirement."""
import argparse
from pathlib import Path
from project_state import read, save, digest


def ledger(root):
    path = Path(root) / 'review-findings.json'
    return read(path) if path.exists() else {'schema': 1, 'findings': []}


def page_id(root, number):
    for row in read(Path(root) / 'build.json')['pages']:
        if row['page'] == number:
            return row['id']
    raise ValueError('Unknown finding page')


def add(root, page, stage, issue, origin, screenshot_sha256, key=None):
    if stage not in ('html', 'ppt') or origin not in ('user', 'agent', 'style-review'):
        raise ValueError('Unknown finding stage or origin')
    if not issue.strip() or not screenshot_sha256:
        raise ValueError('A finding needs a concrete issue and inspected screenshot')
    value = ledger(root)
    # Historical style findings keep their original page identity after reordering.
    if key:
        for row in value['findings']:
            if row['key'] == key:return row['id']
    ident = page_id(root, page)
    key = key or digest([ident, stage, issue, screenshot_sha256])[:16]
    for row in value['findings']:
        if row['key'] == key:
            return row['id']
    number = len(value['findings']) + 1
    value['findings'].append({'id': f'F{number:04}', 'key': key, 'page_id': ident,
        'stage': stage, 'issue': issue, 'origin': origin, 'status': 'open',
        'failed_screenshot_sha256': screenshot_sha256})
    save(Path(root) / 'review-findings.json', value)
    return f'F{number:04}'


def require(root, stage=None):
    rows = [r for r in ledger(root)['findings'] if r['status'] == 'open'
            and (stage is None or r['stage'] == stage)]
    if rows:
        raise ValueError('Unresolved review findings: ' + '; '.join(r['id'] + ': ' + r['issue'] for r in rows))


def resolve(root, ident, observation, accepted_basis=None):
    if len(observation.strip()) < 20:
        raise ValueError('Describe the repair and visual verification concretely')
    value = ledger(root)
    row = next((r for r in value['findings'] if r['id'] == ident), None)
    if not row or row['status'] != 'open':
        raise ValueError('Choose an open finding')
    if accepted_basis is not None:
        if not accepted_basis.strip():
            raise ValueError('Record the explicit user acceptance or changed requirement')
        row.update(status='accepted-by-user', acceptance_basis=accepted_basis)
    else:
        from review_gate import evidence
        build = read(Path(root) / 'build.json')
        number = next((r['page'] for r in build['pages'] if r['id'] == row['page_id']), None)
        if number is None:
            raise ValueError('Finding page is absent; a scope change must be explicitly accounted for')
        current = evidence(Path(root), row['stage'])[str(number)]
        if current['screenshot_sha256'] == row['failed_screenshot_sha256']:
            raise ValueError('Same rejected pixels: a new approval sentence is not a repair')
        row.update(status='resolved', resolved_evidence=current)
    row['resolution_observation'] = observation
    save(Path(root) / 'review-findings.json', value)
    return row


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['open', 'resolve', 'check'])
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--stage', choices=['html', 'ppt'])
    p.add_argument('--page', type=int)
    p.add_argument('--issue')
    p.add_argument('--origin', choices=['user', 'agent'], default='agent')
    p.add_argument('--id')
    p.add_argument('--observation')
    p.add_argument('--accepted-basis')
    a = p.parse_args()
    if a.action == 'open':
        if not a.page or not a.stage or not a.issue:
            p.error('open needs --page, --stage, --issue')
        from review_gate import evidence
        ev = evidence(a.out, a.stage)[str(a.page)]
        print(add(a.out, a.page, a.stage, a.issue, a.origin, ev['screenshot_sha256']))
    elif a.action == 'resolve':
        if not a.id or not a.observation:
            p.error('resolve needs --id and --observation')
        print(resolve(a.out, a.id, a.observation, a.accepted_basis))
    else:
        require(a.out, a.stage)
        print('No open findings for this stage.')
