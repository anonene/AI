"""Verify that each demanding reference-led page family has a current PPT pilot."""
import hashlib
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree
from zipfile import BadZipFile

from check_pilot_scores import check as check_scores
from project_state import Q, checked, digest, read, save, sha
from style_review import comparison_evidence, current as current_style, targets

REGISTRY = 'pilot-receipts.json'
XLINK = '{http://www.w3.org/1999/xlink}href'
URL_ID = re.compile(r'url\(#([^)]+)\)')


def requirements(root, build):
    plan_path = root / 'project/plan.json'
    plan = read(plan_path) if plan_path.is_file() else {}
    if plan.get('brief', {}).get('design_protocol') != 'reference-detail-v2':
        return {}, {}

    profile = read(root / 'project/style-profile.json')
    declared = targets(profile)
    slides = {slide['id']: slide for slide in plan['slides']}
    families = {}
    anchored = {}
    for row in build['pages']:
        slide = slides[row['id']]
        family = slide.get('page_style', {}).get('family', 'default')
        use = slide.get('reference_use', {})
        if use.get('pages'):
            anchored.setdefault(family, []).append(row['id'])
        applicable = {
            key: {field: value for field, value in target.items() if field != 'pages'}
            for key, target in declared.items() if row['page'] in target['pages']
        }
        if applicable:
            families.setdefault(family, {})[row['id']] = (row, applicable, use)

    for family, page_ids in anchored.items():
        if family not in families:
            raise ValueError(
                f'Pilot family {family} ({", ".join(page_ids)}) needs a reference style target '
                'on a representative page in project/style-profile.json'
            )
    return profile, families


def shared_profile(profile, family):
    common = {key: value for key, value in profile.items() if key != 'style_targets'}
    if 'visual_system' in common:
        system = dict(common['visual_system'])
        system['page_families'] = {family: system.get('page_families', {}).get(family)}
        common['visual_system'] = system
    return common


def representative_digest(root, row):
    source = checked(root, row['svg'])
    svg = ElementTree.parse(source).getroot()
    prefix = f"p{row['page']}-"
    ids = {
        value: 'p#-' + value[len(prefix):]
        for el in svg.iter() if (value := el.get('id', '')).startswith(prefix)
    }
    images = []
    for element in svg.iter():
        for key, value in element.attrib.items():
            if key == 'id':
                value = ids.get(value, value)
            elif key in ('href', XLINK) and value.startswith('#'):
                value = '#' + ids.get(value[1:], value[1:])
            else:
                value = URL_ID.sub(lambda match: f'url(#{ids.get(match[1], match[1])})', value)
            element.set(key, value)
        if element.tag == Q + 'image':
            href = element.get('href') or element.get(XLINK)
            path = checked(root, source.parent / href)
            images.append(sha(path))
    return digest({'svg': ElementTree.tostring(svg, encoding='unicode'), 'images': images})


def proof(root, profile, families, family, pilot, rubric_path, review_path, verified_export):
    pilot_build, exported = verified_export(pilot)
    if len(pilot_build['pages']) != 1:
        raise ValueError('Use a verified single-slide pilot project')
    pilot_row = pilot_build['pages'][0]
    page_id = pilot_row['id']
    pilot_profile, pilot_families = requirements(pilot, pilot_build)
    if not pilot_families.get(family, {}).get(page_id) or page_id not in families[family]:
        raise ValueError('The stable pilot page ID must be a targeted representative of this family')
    full_row, full_targets, full_use = families[family][page_id]
    _, pilot_targets, pilot_use = pilot_families[family][page_id]
    if shared_profile(profile, family) != shared_profile(pilot_profile, family):
        raise ValueError('The shared slide profile or family definition changed')
    if full_targets != pilot_targets:
        changed = sorted(key for key in full_targets.keys() | pilot_targets.keys() if full_targets.get(key) != pilot_targets.get(key))
        raise ValueError('Reference style targets changed: ' + ', '.join(changed))
    if full_use != pilot_use:
        raise ValueError('The representative reference selection changed')
    source_digest = representative_digest(root, full_row)
    if source_digest != representative_digest(pilot, pilot_row):
        raise ValueError('The representative page SVG or image content changed')

    rubric, review = read(rubric_path), read(review_path)
    if rubric.get('schema') != 2 or review.get('schema') != 2:
        raise ValueError('Use schema 2 for both pilot scoring documents')
    scores = check_scores(rubric_path, review_path)
    if scores['status'] != 'passed':
        raise ValueError('Pilot score rejected: ' + '; '.join(scores['failures']))
    if pilot_build.get('review_archive_required'):
        from review_archive import DIRECTORY, require_latest
        require_latest(pilot / DIRECTORY, 'pilot-score', 'pilot',
                       {'rubric_sha256': sha(rubric_path), 'report_sha256': sha(review_path)}, scores['reviewer'],
                       report=review_path.read_bytes().decode('utf-8'))
    critical = {row['id'] for row in rubric['similarity'] if row.get('critical') is True}
    if missing := sorted(full_targets.keys() - critical):
        raise ValueError('Missing critical pilot similarity criteria for style targets: ' + ', '.join(missing))
    _, rendered_pages, _ = current_style(pilot)
    comparison = comparison_evidence(pilot, 1, rendered_pages)
    evidence = {
        'pptx': exported['pptx_sha256'],
        'ppt_screenshot': sha(pilot / 'ppt-render/01.png'),
        'reference_crop': comparison['reference_sha256'],
    }
    for key, value in evidence.items():
        if value != review['evidence'][key]['sha256'].lower():
            raise ValueError(f'Scored {key} does not match the currently verified single-slide pilot')
    pilot_plan = read(pilot / 'project/plan.json')
    full_plan = read(root / 'project/plan.json')
    for field in ('pages', 'observations', 'poster_studies'):
        original = full_plan['reference_selection'].get(field, {})
        compared = pilot_plan['reference_selection'].get(field, {})
        if any(original.get(key) != compared.get(key) for key in full_use['pages']):
            raise ValueError(f'The original reference {field} changed')
    return {
        'page_id': page_id,
        'rubric_sha256': sha(rubric_path),
        'review_sha256': sha(review_path),
        'representative_sha256': source_digest,
        'profile_sha256': digest(shared_profile(profile, family)),
        'style_targets_sha256': digest(full_targets),
        'family_targets_sha256': digest({
            representative: [target_set, reference_use]
            for representative, (_, target_set, reference_use) in families[family].items()
        }),
        'pilot_build_digest': pilot_build['build_digest'],
        'pilot_pptx_sha256': evidence['pptx'],
        'pilot_render_sha256': evidence['ppt_screenshot'],
        'reference_crop_sha256': evidence['reference_crop'],
    }


def registered_proof(root, profile, families, family, entry, verified_export):
    page_id = entry.get('page_id', '(unknown page)')
    try:
        paths = {}
        for field in ('pilot_out', 'rubric', 'review'):
            path = Path(entry[field])
            if path.anchor and (not path.is_absolute() or path.drive.lower() == root.drive.lower()):
                raise ValueError(f'{field} must be relative unless stored on a different drive')
            paths[field] = (root / path).resolve()
        for field in ('rubric', 'review'):
            if sha(paths[field]) != entry.get(f'{field}_sha256'):
                raise ValueError(f'Registered {field} changed; review and register the pilot again')
        current = proof(root, profile, families, family, paths['pilot_out'], paths['rubric'], paths['review'], verified_export)
        for key, value in current.items():
            if value != entry.get(key):
                raise ValueError(f'Registered pilot evidence changed ({key}); review and register the pilot again')
        return current
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, ElementTree.ParseError) as error:
        raise ValueError(f'Pilot family {family}, page {page_id}: {error}') from error


def registry(root):
    path = root / REGISTRY
    if not path.exists():
        return {'schema': 1, 'families': {}}, None
    payload = path.read_bytes()
    data = json.loads(payload.decode('utf-8-sig'))
    if data.get('schema') != 1 or not isinstance(data.get('families'), dict):
        raise ValueError(f'Invalid {REGISTRY}')
    return data, hashlib.sha256(payload).hexdigest()


@contextmanager
def registration_lock(root):
    # The OS releases this lock if a registering process stops partway through.
    with (root / 'pilot-receipts.lock').open('a+b') as lock:
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        yield


def require(root, build, verified_export):
    profile, families = requirements(root, build)
    if not families:
        return {}
    receipt_data, registry_digest = registry(root)
    entries = receipt_data['families']
    results = {}
    for family, representatives in families.items():
        if not isinstance(entries.get(family), dict):
            raise ValueError(
                f'Missing registered pilot for family {family} ({", ".join(representatives)}); '
                'run review_gate.py register-pilot'
            )
        results[family] = registered_proof(root, profile, families, family, entries[family], verified_export)
    return {'registry_sha256': registry_digest, 'families': results}


def register(root, build, pilot, rubric, review, verified_export):
    profile, families = requirements(root, build)
    if not families:
        raise ValueError('This project has no demanding reference-led page families')
    pilot_build = read(pilot / 'build.json')
    if len(pilot_build['pages']) != 1:
        raise ValueError('Use a verified single-slide pilot project')
    page_id = pilot_build['pages'][0]['id']
    family = next((name for name, rows in families.items() if page_id in rows), None)
    if family is None:
        raise ValueError(f'Pilot page {page_id} is not a targeted representative in the final project')
    try:
        entry = proof(root, profile, families, family, pilot, rubric, review, verified_export)
        for key, path in {'pilot_out': pilot, 'rubric': rubric, 'review': review}.items():
            entry[key] = (Path(os.path.relpath(path, root)) if path.drive.lower() == root.drive.lower() else path).as_posix()
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, ElementTree.ParseError) as error:
        raise ValueError(f'Pilot family {family}, page {page_id}: {error}') from error
    with registration_lock(root):
        data, _ = registry(root)
        data['families'][family] = entry
        staging = root / 'pilot-receipts.tmp'
        save(staging, data)
        staging.replace(root / REGISTRY)
    return {'status': 'registered', 'family': family, 'page_id': page_id, 'review_sha256': entry['review_sha256']}
