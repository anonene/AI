"""Validate the reports and keep page observations tied to current renders."""
import json
import re

from grounded_images import PHOTO_AUTHOR_KEY, PHOTO_CHECK_KEY
from poster_checklist import CHECKLIST_KEY
from production_policy import independent_reviewer
from project_state import digest, read, save, sha
from reference_fidelity import REF_AUTHOR_KEY, REF_CHECK_KEY, unique_object
from review_archive import DIRECTORY, archive_visual, sha_bytes


DENSITY_EVIDENCE_KEY = 'density_intent_digest'
DENSITY_STATUSES = ('passed', 'failed', 'pending')
POSTER_EVIDENCE_KEY = 'poster_intent_digest'
POSTER_AUTHOR_KEY = 'poster_author'
POSTER_CHECKS = ('composition', 'detail', 'roles')
REVIEW_CHECKLISTS = ((CHECKLIST_KEY, 'checklist_sha256', 'poster checklist'),
                    (PHOTO_CHECK_KEY, 'photo_checks_sha256', 'photo edit checklist'),
                    (REF_CHECK_KEY, 'reference_checks_sha256', 'reference relation checklist'))
INDEPENDENT_AUTHOR_KEYS = (POSTER_AUTHOR_KEY, PHOTO_AUTHOR_KEY, REF_AUTHOR_KEY)


def check_page_order(rows, expected, label):
    actual = [row.get('page') for row in rows]
    if actual != expected or any(type(page) is not int for page in actual):
        raise ValueError(f'{label} page order mismatch. Expected {expected}, found {actual}.')


def screenshot_hash(path, page, label):
    actual = sha(path)
    if actual != page.get('screenshot_sha256'):
        raise ValueError(f'{label} page {page["page"]} screenshot changed since rendering')
    return actual


def page_evidence(root, build, stage):
    sources = build['pages']
    if not sources:
        raise ValueError('The build has no pages')
    expected = list(range(1, len(sources) + 1))
    check_page_order(sources, expected, 'Build')
    rows = {}
    if stage == 'html':
        report = read(root / 'preview-report.json')
        if report.get('status') != 'passed' or report.get('build_digest') != build['build_digest']:
            raise ValueError('HTML geometry/font check is failed or stale')
        check_page_order(report['pages'], expected, 'HTML report')
        for source, page in zip(sources, report['pages']):
            number = source['page']
            if page['visual_digest'] != source['visual_digest']:
                raise ValueError(f'HTML page {number} has a stale source fingerprint')
            rows[str(number)] = {
                'visual_digest': page['visual_digest'],
                'measurement_digest': page['measurement_digest'],
                'screenshot_sha256': screenshot_hash(root / f'screenshots/{number:02}.png', page, 'HTML'),
                'environment': report['environment'],
            }
        return rows

    exported = read(root / 'export-manifest.json')
    report = read(root / 'ppt-render-report.json')
    if exported.get('build_digest') != build['build_digest']:
        raise ValueError('PPT export is stale relative to the build')
    pptx_hash = sha(exported['pptx'])
    if exported.get('pptx_sha256') != pptx_hash or report.get('pptx_sha256') != pptx_hash:
        raise ValueError('PPT render/export is stale relative to the actual PPTX')
    if report.get('status') != 'passed':
        raise ValueError('PPT render failed')
    check_page_order(exported['pages'], expected, 'PPT export')
    check_page_order(report['pages'], expected, 'PPT render report')
    for source, exported_page, page in zip(sources, exported['pages'], report['pages']):
        number = source['page']
        if page['visual_fingerprint'] != exported_page['visual_fingerprint']:
            raise ValueError(f'PPT page {number} render does not match the exported slide')
        rows[str(number)] = {
            'visual_fingerprint': page['visual_fingerprint'],
            'screenshot_sha256': screenshot_hash(root / f'ppt-render/{number:02}.png', page, 'PPT'),
            'renderer': report['renderer'],
            'source_visual_digest': source['visual_digest'],
        }
    return rows


_PAGE_PREFIX = re.compile(
    r'^\s*(?:第\s*\d+\s*页\s*[:：.、–-]?\s*|(?:page|p)\s*\d+(?:\s*[:：.、–-]\s*|\s+|$))',
    re.IGNORECASE,
)


def note_key(note):
    if not isinstance(note, str):
        return ''
    return ' '.join(_PAGE_PREFIX.sub('', note, count=1).casefold().split())


def valid_density_note(note, allowed=DENSITY_STATUSES):
    return (isinstance(note, dict) and note.get('status') in allowed
            and len(note_key(note.get('observation'))) >= 12)


def valid_poster_notes(notes, allowed=DENSITY_STATUSES):
    return (isinstance(notes, dict) and set(notes) == set(POSTER_CHECKS)
            and all(valid_density_note(notes[key], allowed) for key in POSTER_CHECKS)
            and len({note_key(notes[key]['observation']) for key in POSTER_CHECKS}) == len(POSTER_CHECKS))


def valid_observed_lines(note, row):
    if 'expected_lines' not in row:
        return True
    lines = note.get('observed_lines')
    if lines is None:
        return note['status'] == 'pending'
    return type(lines) is int and lines >= 0 and (note['status'] != 'passed' or lines == row['expected_lines'])


def valid_checklist(notes, expected, allowed=DENSITY_STATUSES):
    return (isinstance(notes, dict) and notes.keys() == expected.keys()
            and all(valid_density_note(note, allowed) and valid_observed_lines(note, expected[key])
                    for key, note in notes.items())
            and len({note_key(note['observation']) for note in notes.values()}) == len(expected))


def current_observations(rows, saved):
    return {
        page: entry['observation']
        for page, entry in saved.items()
        if isinstance(entry, dict) and page in rows and entry.get('evidence') == rows[page]
        and len(note_key(entry.get('observation'))) >= 12
        and (DENSITY_EVIDENCE_KEY not in rows[page] or valid_density_note(entry.get('density'), ('passed',)))
        and (POSTER_EVIDENCE_KEY not in rows[page] or valid_poster_notes(entry.get('poster'), ('passed',)))
        and all(key not in rows[page] or valid_checklist(entry.get(key), rows[page][key], ('passed',))
                for key, _, _ in REVIEW_CHECKLISTS)
        and all(key not in rows[page] or independent_reviewer(entry.get('reviewer'), rows[page][key])
                for key in INDEPENDENT_AUTHOR_KEYS)
    }


def reused_notes(rows, observations):
    hashes_by_note = {}
    for page, note in observations.items():
        hashes_by_note.setdefault(note_key(note), set()).add(rows[page]['screenshot_sha256'])
    return {page for page, note in observations.items() if len(hashes_by_note[note_key(note)]) > 1}


def pending_pages(root, stage, rows):
    path = root / 'visual-review.json'
    saved = read(path).get(stage, {}) if path.exists() else {}
    current = current_observations(rows, saved)
    reused = reused_notes(rows, current)
    accepted_posters = {page: saved[page]['poster'] for page in current if POSTER_EVIDENCE_KEY in rows[page]}
    for aspect in POSTER_CHECKS:
        reused.update(reused_notes(rows, {
            page: notes[aspect]['observation'] for page, notes in accepted_posters.items()
        }))
    sequence = 'deck-variation'
    reused.update(reused_notes(rows, {
        page: saved[page][REF_CHECK_KEY][sequence]['observation'] for page in current
        if sequence in rows[page].get(REF_CHECK_KEY, {})
    }))
    return [int(page) for page in rows if page not in current or page in reused]


def read_reviewer_file(raw):
    return json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_object)


def matches_observation(checked, original):
    if isinstance(checked, dict):
        return isinstance(original, dict) and all(matches_observation(value, original.get(key))
                                                   for key, value in checked.items())
    return checked == original


def verify_reviewer_file(root, page, archived, observed):
    ident = archived['artifacts'].get('reviewer_file_sha256')
    if not isinstance(ident, str) or not re.fullmatch(r'[0-9a-f]{64}', ident):
        raise ValueError(f'Page {page} needs the original independent reviewer file')
    path = root / DIRECTORY / 'reviewer-files' / f'{ident}.json'
    if not path.is_file() or sha_bytes(raw := path.read_bytes()) != ident:
        raise ValueError(f'Page {page} original reviewer file is missing or changed')
    report = read_reviewer_file(raw)
    original = report.get(page) if isinstance(report, dict) else None
    if (not isinstance(original, dict) or original != archived['report']
            or not matches_observation(observed, original)):
        raise ValueError(f'Page {page} does not match the original reviewer verdict')


def save_observations(root, stage, rows, observations, *, source=None, reviewer_sha256=None):
    """Validate the entire batch before writing any observations."""
    if not isinstance(observations, dict) or not observations:
        raise ValueError('Provide an object mapping page numbers to visual observations')
    strict = any(REF_CHECK_KEY in rows.get(page, {}) for page in observations)
    if strict and (source is None or sha_bytes(source) != reviewer_sha256 or read_reviewer_file(source) != observations):
        raise ValueError('Use the unchanged original independent reviewer file and the SHA256 supplied by its reviewer')
    entries = {}
    for page, value in observations.items():
        if page not in rows:
            raise ValueError(f'Unknown page {page}')
        entry = value.copy() if isinstance(value, dict) else {'observation': value}
        note = entry.get('observation')
        if len(note_key(note)) < 12:
            raise ValueError(f'Page {page} needs a concrete visual observation')
        normalized = {'observation': note}
        required_authors = [rows[page][key] for key in INDEPENDENT_AUTHOR_KEYS if key in rows[page]]
        if required_authors:
            reviewer = entry.get('reviewer')
            if not all(independent_reviewer(reviewer, author) for author in required_authors):
                review_type = ('reference fidelity' if REF_AUTHOR_KEY in rows[page] else
                               'poster' if POSTER_AUTHOR_KEY in rows[page] else 'photo edit')
                raise ValueError(f'Page {page} needs the independent {review_type} subagent reviewer ID')
            normalized['reviewer'] = reviewer
        elif isinstance(entry.get('reviewer'), str) and entry['reviewer'].strip():
            normalized['reviewer'] = entry['reviewer']
        if DENSITY_EVIDENCE_KEY in rows[page] or 'density' in entry:
            density = entry.get('density')
            if not valid_density_note(density):
                raise ValueError(f'Page {page} needs a density status and an observation from the current render')
            normalized['density'] = {
                'status': density['status'], 'observation': density['observation'],
            }
        if POSTER_EVIDENCE_KEY in rows[page] or 'poster' in entry:
            poster = entry.get('poster')
            if not valid_poster_notes(poster):
                raise ValueError(f'Page {page} needs separate poster observations for composition, detail and roles')
            normalized['poster'] = {
                key: {field: poster[key][field] for field in ('status', 'observation')}
                for key in POSTER_CHECKS
            }
        for category, fingerprint_key, label in REVIEW_CHECKLISTS:
            if category not in rows[page]:
                continue
            expected = rows[page][category]
            checklist = entry.get(category)
            observed = checklist.keys() if isinstance(checklist, dict) else set()
            if missing := expected.keys() - observed:
                raise ValueError(f"Page {page} {label} is missing: {', '.join(sorted(missing))}")
            if (entry.get('screenshot_sha256') != rows[page]['screenshot_sha256']
                    or entry.get(fingerprint_key) != digest(expected)):
                raise ValueError(f'Page {page} {label} needs the current screenshot and checklist fingerprints')
            if not valid_checklist(checklist, expected):
                lines = ' and matching observed line counts for passes' if category == CHECKLIST_KEY else ''
                raise ValueError(f'Page {page} {label} needs a distinct verdict per row{lines}')
            normalized[category] = {key: {field: note[field] for field in ('status', 'observation')}
                                    for key, note in checklist.items()}
            for key, row in expected.items():
                if 'expected_lines' in row:
                    normalized[category][key]['observed_lines'] = checklist[key].get('observed_lines')
        entries[page] = normalized

    path = root / 'visual-review.json'
    review = read(path) if path.exists() else {}
    saved = review.setdefault(stage, {})
    current = current_observations(rows, saved)
    current.update({page: entry['observation'] for page, entry in entries.items()})
    reused = reused_notes(rows, current).intersection(observations)
    if reused:
        numbers = ', '.join(sorted(reused, key=int))
        raise ValueError(f'Pages {numbers} reuse an observation across different renders. '
                         'Record an observation specific to each inspected page.')

    if strict:
        snapshot = root / DIRECTORY / 'reviewer-files' / f'{reviewer_sha256}.json'
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        try:
            with snapshot.open('xb') as handle:
                handle.write(source)
        except FileExistsError:
            if snapshot.read_bytes() != source:
                raise ValueError('The original reviewer archive changed')
    for page, entry in entries.items():
        if 'reviewer' in entry:
            archive_visual(root, stage, page, rows[page], observations[page], entry,
                           reviewer_file=reviewer_sha256 if REF_CHECK_KEY in rows[page] else None)
        saved[page] = {'evidence': rows[page], **entry}
    save(path, review)
    from review_findings import add
    for page, entry in entries.items():
        for category in ('poster', CHECKLIST_KEY, PHOTO_CHECK_KEY, REF_CHECK_KEY):
            for aspect, observation in entry.get(category, {}).items():
                if observation['status'] == 'failed':
                    subject = {PHOTO_CHECK_KEY: 'Photo edit', REF_CHECK_KEY: 'Reference fidelity'}.get(category, 'Poster')
                    add(root, int(page), stage, f'{subject} {aspect} — {observation["observation"]}', 'agent',
                        rows[page]['screenshot_sha256'])


def check_current_export(path, manifest, actual):
    expected = [(page['part'], page['visual_fingerprint']) for page in manifest['pages']]
    observed = [(page['part'], page['visual_fingerprint']) for page in actual['pages']]
    if observed != expected or sha(path) != manifest['pptx_sha256']:
        raise ValueError('Actual PPTX changed since the recorded export')
