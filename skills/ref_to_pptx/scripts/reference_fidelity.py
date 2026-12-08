"""Validate independent original-reference decisions and carry them into visual review."""

import hashlib
import json
import re
from pathlib import Path

from production_policy import independent_reviewer, poster_review_applies
from project_state import checked, read
from workflow_version import require_version


PROTOCOL = 'independent-relations-v1'
REF_CHECK_KEY = 'reference_relation_checks'
REF_AUTHOR_KEY = 'reference_relation_author'
PORTABLE_ID = re.compile(r'[a-z0-9][a-z0-9_-]*')
SHA256 = re.compile(r'[0-9a-f]{64}')


def used_references(plan):
    return {ref for slide in plan.get('slides', []) for ref in slide.get('reference_use', {}).get('pages', [])}


def enabled(plan):
    brief = plan.get('brief', {})
    return bool(used_references(plan)) and (
        brief.get('reference_fidelity_protocol') == PROTOCOL
        or brief.get('design_protocol') == 'reference-detail-v2'
        or any(poster_review_applies(plan, slide) for slide in plan.get('slides', []))
    )


def reference_file(base, location, field):
    if not isinstance(location, str) or not location.strip() or Path(location).is_absolute() or Path(location).drive:
        raise ValueError(f'{field} needs a local path relative to the plan directory')
    try:
        return checked(Path(base), location)
    except ValueError as error:
        raise ValueError(f'{field} must stay inside the plan directory') from error


def checked_bytes(path, expected, field):
    if not isinstance(expected, str) or not SHA256.fullmatch(expected):
        raise ValueError(f'{field} needs a lowercase SHA-256')
    try:
        payload = path.read_bytes()
    except OSError as error:
        raise ValueError(f'{field} cannot be read at {path}') from error
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError(f'{field} changed since independent reference review')
    return payload


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'The independent reference report repeats JSON key {key}')
        result[key] = value
    return result


def require_region(region, field):
    if (not isinstance(region, list) or len(region) != 4
            or any(type(value) not in (int, float) or not 0 <= value <= 1 for value in region)):
        raise ValueError(f'{field} needs four normalized page coordinates [x, y, width, height]')
    x, y, width, height = region
    if not width or not height or x + width > 1 + 1e-9 or y + height > 1 + 1e-9:
        raise ValueError(f'{field} must locate a nonempty region inside the page')


def validate_relation(relation, field):
    if not isinstance(relation, dict):
        raise ValueError(f'{field} needs a visible relationship and a failure condition')
    require_region(relation.get('region'), field + '.region')
    for key in ('observation', 'failure'):
        value = relation.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f'{field}.{key} must describe something inspectable in this region')
    challenge = relation.get('challenge')
    if ('challenge' not in relation or (challenge is not None
            and (not isinstance(challenge, str) or not PORTABLE_ID.fullmatch(challenge)))):
        raise ValueError(f'{field}.challenge needs an explicit portable pilot challenge ID or null')


def source_report(plan, base, *, partial=False):
    """Read the independent original report and verify its current local image evidence."""
    intake = plan.get('content_intake') or {}
    if base is None:
        raise ValueError('Use the authoring plan directory to verify the original-reference report')
    study = intake.get('reference_study') or {}
    receipt = reference_file(base, study.get('fidelity_receipt'), 'Independent original-reference report')
    payload = checked_bytes(receipt, study.get('fidelity_receipt_sha256'), 'Independent original-reference report')
    try:
        report = json.loads(payload.decode('utf-8-sig'), object_pairs_hook=unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError('Independent original-reference report must be UTF-8 JSON') from error
    if not isinstance(report, dict) or not independent_reviewer(report.get('reviewer'), intake.get('author')):
        raise ValueError('Original-reference relationships must come from a reviewer independent of the author')
    require_version(report.get('workflow_sha256'), label='original-reference reviewer report')
    references = report.get('references')
    if not isinstance(references, dict):
        raise ValueError('Independent original-reference report needs a references object keyed by source ID')
    used = used_references(plan)
    if missing := used - references.keys():
        raise ValueError('Independent original-reference report is missing sources: ' + ', '.join(sorted(missing)))
    if not partial and (unexpected := references.keys() - used):
        raise ValueError('Independent original-reference report contains unused sources: ' + ', '.join(sorted(unexpected)))
    for ref, entry in references.items():
        if not isinstance(entry, dict) or not isinstance(entry.get('relations'), dict) or not entry['relations']:
            raise ValueError(f'Original reference {ref} needs independently identified visual relationships')
        image = reference_file(base, entry.get('image'), f'Original reference image {ref}')
        expected = entry.get('sha256')
        if not isinstance(expected, str) or not SHA256.fullmatch(expected):
            raise ValueError(f'Original reference image {ref} needs a lowercase SHA-256')
        if ref in used:
            data = checked_bytes(image, expected, f'Original reference image {ref}')
            if not (data.startswith((b'\x89PNG\r\n\x1a\n', b'\xff\xd8\xff'))
                    or (data.startswith(b'RIFF') and data[8:12] == b'WEBP')):
                raise ValueError(f'Original reference {ref} needs a local rendered PNG, JPEG or WebP page')
        for ident, relation in entry['relations'].items():
            if not isinstance(ident, str) or not PORTABLE_ID.fullmatch(ident):
                raise ValueError(f'Original reference {ref} has a nonportable relationship ID: {ident}')
            validate_relation(relation, f'{ref}:{ident}')
    return report


def compiled_rows(root, plan):
    """Use the source and workflow pinned when this preview was initialized."""
    path = root / 'project/reference-fidelity.json'
    if not path.is_file():
        return None, {}
    proof = read(path)
    require_version(proof.get('workflow_sha256'), label='reference-fidelity build')
    declared = plan.get('content_intake', {}).get('reference_study', {}).get('fidelity_receipt_sha256')
    if proof.get('fidelity_sha256') != declared:
        raise ValueError('The frozen original-reference report changed after build initialization')
    base = (root / proof['plan_base']).resolve()
    if len(plan['slides']) > 1:
        from review_archive import DIRECTORY, rounds
        expansion = proof.get('expansion_sha256')
        if not isinstance(expansion, str) or not SHA256.fullmatch(expansion):
            raise ValueError('The compiled deck needs its independent expansion decision')
        original_history = rounds(base / DIRECTORY, 'expansion', 'deck')
        copied_history = rounds(root / DIRECTORY, 'expansion', 'deck')
        for history in (original_history, copied_history):
            current = history[-1] if history else {}
            version = current.get('version', {})
            if (current.get('id') != expansion or current.get('verdict') != 'passed'
                    or version.get('workflow_sha256') != proof['workflow_sha256']
                    or version.get('full_plan_sha256') != proof.get('expansion_plan_sha256')):
                raise ValueError('The compiled deck’s independent expansion decision is missing or superseded')
    return base, page_rows(plan, source_report(plan, base, partial=True))


def page_rows(plan, report):
    """Bind each source relationship to its counterpart on every applicable output page."""
    result = {}
    for slide in plan.get('slides', []):
        page_id = slide['id']
        locations = slide.get('design', {}).get('reference_fidelity', {})
        label = f'{page_id}.design.reference_fidelity'
        if not isinstance(locations, dict):
            raise ValueError(f'{label} needs reviewed relationship IDs and their output regions')
        expected = {}
        for ref in slide.get('reference_use', {}).get('pages', []):
            source = report['references'][ref]
            for ident, relation in source['relations'].items():
                key = f'{ref}:{ident}'
                expected[key] = {
                    'reference': ref,
                    'original': source['image'],
                    'original_sha256': source['sha256'],
                    'reference_region': relation['region'],
                    'reference_observation': relation['observation'],
                    'failure': relation['failure'],
                    'challenge': relation['challenge'],
                }
        if missing := expected.keys() - locations.keys():
            raise ValueError(f'{label} is missing frozen original relationships: ' + ', '.join(sorted(missing)))
        if extra := locations.keys() - expected.keys():
            raise ValueError(f'{label} has relationships not present in its original reference report: '
                             + ', '.join(sorted(extra)))
        for key, row in expected.items():
            output_region = locations[key]
            require_region(output_region, f'{label}.{key}')
            row['output_region'] = output_region
        if expected:
            result[page_id] = expected
    return result


def pilot_coverage(plan, rows, selected):
    """Check whether the selected representative pages exercise each reviewed visual challenge."""
    page_ids = {slide['id'] for slide in plan['slides']}
    if not selected or not set(selected) <= page_ids & rows.keys():
        raise ValueError('Each selected reference pilot must have frozen relationships on a planned page')
    required = {row['challenge'] for relationships in rows.values() for row in relationships.values()
                if row['challenge'] is not None}
    covered = {}
    for page_id in sorted(set(selected)):
        challenges = {row['challenge'] for row in rows[page_id].values() if row['challenge'] is not None}
        for challenge in sorted(challenges):
            covered.setdefault(challenge, []).append(page_id)
    if missing := required - covered.keys():
        raise ValueError('Reference pilots do not exercise the independent visual challenges: ' + ', '.join(sorted(missing)))
    return covered
