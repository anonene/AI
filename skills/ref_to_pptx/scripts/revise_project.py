"""Apply a version-checked SVG patch and refresh the project preview."""
import argparse
import base64
import copy
import hashlib
import io
import json
import math
import re
import tempfile
import xml.etree.ElementTree as E
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from content_gate import require as require_content_review
from grounded_images import review_rows as photo_review_rows
from plan_project import documents, index, validate as validate_plan
from font_trials import TRIAL, check_svg as check_trial_fonts, validate_trials
from type_peers import verify_svg_peers
from project_state import Q, checked, read, refresh, validate_svg, verify_manifest
from review_archive import DIRECTORY as REVIEW_HISTORY

XLINK_HREF = '{http://www.w3.org/1999/xlink}href'
RASTER_MIME = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}
SHA256 = re.compile(r'[0-9a-f]{64}')
STYLE_ATTRS = {
    'x', 'y', 'width', 'height', 'text-anchor', 'transform', 'font-size', 'font-weight',
    'fill', 'stroke', 'stroke-width', 'd', 'x1', 'y1', 'x2', 'y2', 'data-pptx-frame',
    'font-family', 'letter-spacing', 'opacity', 'viewBox', 'preserveAspectRatio',
    'offset', 'stop-color', 'stop-opacity', 'clip-path', 'mask', 'filter', TRIAL,
    'aria-label', 'data-east-asian-font',
}
PAGE_DESIGN_FIELDS = {'layout', 'design', 'reference_use', 'visuals', 'visual_rationale', 'font_review', 'type_peers'}


@dataclass
class PreparedRevision:
    root: Path
    request: dict
    files: dict
    reused_images: dict
    previews: dict
    result: dict


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, indent=2).encode('utf-8')


def nonempty(value, message):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(message)
    return value


def image_href(image):
    return image.get('href') or image.get(XLINK_HREF, '')


def local_image(root, svg_path, image):
    path = checked(root, svg_path.parent / image_href(image))
    if not path.is_relative_to(root / 'project/images') or path.suffix.lower() not in RASTER_MIME:
        raise ValueError('Image must be an existing project raster')
    return path


def check_raster(suffix, data):
    if suffix not in RASTER_MIME:
        raise ValueError('Replacement must be a PNG, JPEG or WebP raster')
    from PIL import Image

    try:
        with Image.open(io.BytesIO(data)) as image:
            if Image.MIME.get(image.format) != RASTER_MIME[suffix]:
                raise ValueError('Image data does not match its raster extension')
            image.verify()
        with Image.open(io.BytesIO(data)) as image:
            image.load()
    except (OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise ValueError('Replacement is not a readable raster') from error


def set_attrs(svg, element, attrs):
    tag = element.tag.removeprefix(Q)
    for key, value in attrs.items():
        if key not in STYLE_ATTRS:
            raise ValueError('Unsupported geometry/style attribute: ' + key)
        if type(value) not in (str, int, float):
            raise ValueError('Attribute must be a string or number: ' + key)
        val = str(value).strip()
        if not val or (type(value) is float and not math.isfinite(value)):
            raise ValueError('Attribute needs a finite value: ' + key)
        if key in ('fill', 'stroke', 'stop-color'):
            local_paint = re.fullmatch(r'url\(#([^\s()]+)\)', val)
            if local_paint:
                if not any(node.get('id') == local_paint[1] for node in svg.iter()):
                    raise ValueError('Unknown SVG paint reference: ' + val)
            elif not re.fullmatch(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})|[A-Za-z]+|(?:rgb|rgba|hsl|hsla)\([0-9.,% +/\-]+\)', val):
                raise ValueError('Use a static paint value or a local SVG paint reference')
        local_layers = {'clip-path': 'clipPath', 'mask': 'mask', 'filter': 'filter'}
        if key in local_layers and val != 'none':
            match = re.fullmatch(r'url\(#([^\s()]+)\)', val)
            if not match or not any(node.get('id') == match[1] for node in svg.iter(Q + local_layers[key])):
                raise ValueError('Use an existing local SVG ' + key + ' definition')
        if key in ('font-family', 'letter-spacing', 'data-east-asian-font') and tag not in ('text', 'tspan', 'g'):
            raise ValueError(key + ' requires a text element or group')
        if key == 'font-family' and not re.fullmatch(r"[\w ',\".-]+", val):
            raise ValueError('font-family must contain literal font names')
        if key == 'viewBox':
            if tag != 'svg' or element is svg:
                raise ValueError('Crop viewBox edits require an existing nested SVG')
            coordinates = [float(part) for part in re.split(r'[\s,]+', val)]
            if len(coordinates) != 4 or not all(map(math.isfinite, coordinates)) or min(coordinates[-2:]) <= 0:
                raise ValueError('Crop viewBox needs four finite values and positive dimensions')
            val = ' '.join(re.split(r'[\s,]+', val))
        if key == 'preserveAspectRatio':
            if tag not in ('image', 'svg') or not re.fullmatch(r'none|x(?:Min|Mid|Max)Y(?:Min|Mid|Max)(?: (?:meet|slice))?', val):
                raise ValueError('Use a supported preserveAspectRatio on an image or SVG')
        if key in ('offset', 'stop-color', 'stop-opacity') and tag != 'stop':
            raise ValueError(key + ' requires an existing gradient stop')
        if key in ('opacity', 'offset', 'stop-opacity'):
            upper = 100 if val.endswith('%') else 1
            if not 0 <= float(val.removesuffix('%')) <= upper:
                raise ValueError('Value out of range for ' + key)
        element.set(key, val)


def check_crops(svg, changed):
    """Keep edited picture windows inside the author's existing image geometry."""
    for window in svg.iter(Q + 'svg'):
        images = list(window)
        if window is svg or len(images) != 1 or images[0].tag != Q + 'image':
            continue
        picture = images[0]
        if window not in changed and picture not in changed:
            continue
        if window.get('preserveAspectRatio') != 'none' or picture.get('preserveAspectRatio') != 'none':
            raise ValueError('Native picture crop wrappers require preserveAspectRatio=none')
        ix, iy = (float(picture.get(key, '0')) for key in ('x', 'y'))
        iw, ih = (float(picture.get(key, '0')) for key in ('width', 'height'))
        x, y, width, height = map(float, window.get('viewBox', '').split())
        if (ix != 0 or iy != 0 or min(iw, ih, width, height) <= 0 or x < 0 or y < 0
                or x + width > iw + 1e-5 or y + height > ih + 1e-5):
            raise ValueError('Crop must be filled by its existing source picture geometry')


def update_text(svg, node, edit):
    if 'text' in edit:
        if node.tag != Q + 'text' or len(node):
            raise ValueError('Plain text edits require a plain text node; use lines/runs explicitly for rich text.')
        node.text = str(edit['text'])
    if 'lines' not in edit and 'runs' not in edit:
        return
    if node.tag != Q + 'text':
        raise ValueError('lines/runs require a text element')
    for child in list(node):
        node.remove(child)
    if 'lines' in edit:
        lines = edit['lines']
        leading = edit.get('leading')
        if not isinstance(lines, list) or not lines or any(not isinstance(line, str) for line in lines):
            raise ValueError('lines must be a nonempty list of strings')
        if len(lines) > 1 and (type(leading) not in (int, float) or not math.isfinite(leading) or leading <= 0):
            raise ValueError('Explicit positive leading is required')
        node.text = lines[0]
        for line in lines[1:]:
            position = edit.get('attrs', {}).get('x', node.get('x', '0'))
            E.SubElement(node, Q + 'tspan', x=str(position), dy=str(leading)).text = line
    if 'runs' in edit:
        runs = edit['runs']
        if not isinstance(runs, list) or not runs:
            raise ValueError('runs must be a nonempty list')
        node.text = None
        for run in runs:
            span = E.SubElement(node, Q + 'tspan')
            if 'color' in run:
                set_attrs(svg, span, {'fill': run['color']})
            else:
                span.set('fill', node.get('fill', '#111821'))
            span.text = run['text']
    for key in list(node.attrib):
        if key.startswith('data-paragraph') or key in ('data-pptx-text-model', 'data-pptx-text-baseline'):
            del node.attrib[key]


def replace_image(root, svg_path, target, edit, patch_dir, files, reused_images):
    images = list(target.iter(Q + 'image'))
    if len(images) != 1:
        raise ValueError('Image replacement must target one image or its named single-image wrapper')
    image = images[0]
    original = local_image(root, svg_path, image)
    spec = edit['image']
    before = edit['expect']
    expected = before.get('image_sha256')
    if not isinstance(expected, str) or not SHA256.fullmatch(expected) or hashlib.sha256(original.read_bytes()).hexdigest() != expected:
        raise ValueError('Image replacement needs the current expect.image_sha256: ' + edit['id'])
    if 'image_href' in before and before['image_href'] != image_href(image):
        raise ValueError('Image link precondition failed: ' + edit['id'])
    source = nonempty(spec.get('source'), 'Image replacement requires a source and rights locator')
    supplied = (patch_dir / nonempty(spec.get('path'), 'Image replacement requires a local path')).resolve()
    data = supplied.read_bytes()
    new_sha = hashlib.sha256(data).hexdigest()
    if spec.get('sha256') != new_sha:
        raise ValueError('Replacement image SHA-256 does not match: ' + str(supplied))
    suffix = supplied.suffix.lower()
    check_raster(suffix, data)
    destination = checked(root, Path('project/images') / (new_sha[:20] + suffix))
    if destination.exists():
        if destination.read_bytes() != data:
            raise ValueError('Hash-addressed project image would be overwritten: ' + destination.name)
        reused_images[destination] = new_sha
    elif destination in files and files[destination] != data:
        raise ValueError('Multiple replacements would write different bytes to ' + destination.name)
    else:
        files[destination] = data
    image.set('href', '../images/' + destination.name)
    image.attrib.pop(XLINK_HREF, None)
    return image, original.name, destination.name, expected, new_sha, source


def page_preview(root, svg_path, svg, files):
    display = copy.deepcopy(svg)
    digests = set()
    for image in display.iter(Q + 'image'):
        path = local_image(root, svg_path, image)
        data = files[path] if path in files else path.read_bytes()
        digests.add(hashlib.sha256(data).hexdigest())
        image.set('href', 'data:' + RASTER_MIME[path.suffix.lower()] + ';base64,' + base64.b64encode(data).decode('ascii'))
        image.attrib.pop(XLINK_HREF, None)
    return E.tostring(display, encoding='unicode'), digests


def record_image_sources(root, trees, replacements, files):
    path = root / 'project/image_sources.json'
    sources = read(path)
    for page, (image, old_name, new_name, _old_sha, _new_sha, source) in replacements:
        svg = trees[page]
        images = list(svg.iter(Q + 'image'))
        page_rows = [row for row in sources if row['page'] == page]
        parents = {child: parent for parent in svg.iter() for child in parent}
        if len(page_rows) != len(images):
            raise ValueError('Image provenance roster differs from page ' + str(page))
        pos = images.index(image)
        row = page_rows[pos]
        owner = image
        while not owner.get('id') and owner in parents:
            owner = parents[owner]
        slot = owner.get('id', f'p{page}-image-{pos + 1}').removeprefix(f'p{page}-')
        if row['file'] != old_name or row['slot'] != slot:
            raise ValueError('Missing or mismatched image provenance slot: ' + slot)
        row.update(file=new_name, source=source)
    files[path] = json_bytes(sources)


def plan_files(root, manifest, requested, patch_dir, actual_images, replacements, files):
    path = root / 'project/plan.json'
    if not path.is_file():
        if requested is not None or manifest.get('planning_required'):
            raise ValueError('Revisions use the project’s existing page plan')
        return
    original = read(path)
    candidate = original
    if requested is not None:
        candidate_path = (patch_dir / nonempty(requested, 'plan must be a reviewed local JSON path')).resolve()
        photo_base = (root / manifest['photo_plan_base']).resolve() if 'photo_plan_base' in manifest else candidate_path.parent
        candidate = validate_plan(read(candidate_path), photo_policy=manifest.get('photo_grounding_required', False),
                                  source_base=photo_base)
        if (root / 'project/reference-fidelity.json').is_file():
            from content_gate import require_fidelity_items
            from reference_fidelity import compiled_rows
            _, relations = compiled_rows(root, candidate)
            require_fidelity_items(candidate, relations)
        edited_photos = photo_review_rows(candidate) if manifest.get('photo_grounding_required') else {}
        if manifest.get('content_review_required') or edited_photos:
            require_content_review(candidate, candidate_path.parent,
                                   poster_study_depth=manifest.get('poster_study_depth_required', False),
                                   poster_lettering_required=manifest.get('poster_lettering_required', False),
                                   poster_artwork_required=manifest.get('poster_artwork_required', False),
                                   poster_copy_checklist_required=manifest.get('poster_copy_checklist_required', False),
                                   photo_policy=manifest.get('photo_grounding_required', False),
                                   photo_base=photo_base,
                                   archive=root / REVIEW_HISTORY if manifest.get('review_archive_required') or edited_photos else None)
        for key in (original.keys() | candidate.keys()) - {'content_intake', 'slides', 'sources', 'assets', 'font_trials'}:
            if original.get(key) != candidate.get(key):
                raise ValueError('Local revision cannot change the deck plan field: ' + key)
        old_trials = validate_trials(original) or {}
        new_trials = validate_trials(candidate, required=manifest.get('font_trials_required', False)) or {}
        if any(new_trials.get(role) != trial for role, trial in old_trials.items()):
            raise ValueError('Preserve existing font trials and add a new ID for revised font choices')
        if set(new_trials) - set(old_trials):
            validate_trials({'font_trials': {role: new_trials[role] for role in new_trials.keys() - old_trials.keys()}},
                            candidate_path.parent)
        if [slide['id'] for slide in candidate['slides']] != [slide['id'] for slide in original['slides']]:
            raise ValueError('Local revision cannot change the planned page roster')
        old_sources = index(original.get('sources', []), 'sources')
        new_sources = index(candidate.get('sources', []), 'sources')
        if any(new_sources.get(key) != row for key, row in old_sources.items()):
            raise ValueError('Preserve existing source records and add new image sources by ID')
    assets = index(candidate.get('assets', []), 'assets')
    old_assets = index(original.get('assets', []), 'assets')
    for page, previous, slide in zip(manifest['pages'], original['slides'], candidate['slides']):
        number = page['page']
        asset_ids = {visual['asset'] for visual in slide['visuals'] if visual['kind'] == 'raster'}
        if number not in actual_images:
            if previous != slide or any(assets[ident] != old_assets[ident] for ident in asset_ids):
                raise ValueError('Local revision changes an untouched page plan: ' + slide['id'])
            continue
        if any(previous.get(key) != slide.get(key) for key in (previous.keys() | slide.keys()) - PAGE_DESIGN_FIELDS):
            raise ValueError('Local revision may change page design but must preserve planned page content: ' + slide['id'])
        declared = {assets[ident].get('sha256') for ident in asset_ids}
        if actual_images[number] != declared:
            raise ValueError('Updated raster assets need a matching reviewed page plan: ' + slide['id'])
        previous_assets = [old_assets[visual['asset']] for visual in previous['visuals'] if visual['kind'] == 'raster']
        sources = index(candidate.get('sources', []), 'sources')
        for replacement_page, (_image, _old_name, _new_name, old_sha, new_sha, source) in replacements:
            if replacement_page != number:
                continue
            previous_roles = {asset['role'] for asset in previous_assets if asset.get('sha256') == old_sha}
            matching = [assets[ident] for ident in asset_ids if assets[ident].get('sha256') == new_sha]
            if not any(asset['role'] in previous_roles and sources[asset['source']]['locator'] in source for asset in matching):
                raise ValueError('Replacement must keep the planned image role and identify its declared source: ' + slide['id'])
    if requested is not None:
        profile = read(root / 'project/style-profile.json')
        outline, records = documents(candidate, profile)
        files[path] = json_bytes(candidate)
        files[path.with_name('outline.md')] = outline.encode('utf-8')
        files[path.with_name('materials-and-decisions.md')] = records.encode('utf-8')
    return candidate


def prepare(root, patch_path, *, expected_patch_sha256=None):
    root = Path(root).resolve()
    patch_path = Path(patch_path).resolve()
    manifest = verify_manifest(root)
    data = patch_path.read_bytes()
    if expected_patch_sha256 is not None and hashlib.sha256(data).hexdigest() != expected_patch_sha256:
        raise ValueError('Patch bytes changed since the trial preview')
    request = json.loads(data.decode('utf-8-sig'))
    if request.get('base_digest') != manifest['build_digest']:
        raise ValueError('Patch targets another revision; inspect the current source first.')
    edits = request.get('edits')
    if not isinstance(edits, list) or not edits:
        raise ValueError('No edits supplied')
    paths = {row['page']: checked(root, row['svg']) for row in manifest['pages']}
    trees, files, reused_images, replacements, crops = {}, {}, {}, [], {}
    for edit in edits:
        page, ident = edit['page'], edit['id']
        if type(page) is not int or page not in paths:
            raise ValueError('Unknown page')
        if page not in trees:
            trees[page] = E.parse(paths[page]).getroot()
        svg = trees[page]
        nodes = [node for node in svg.iter() if node.get('id') == ident]
        if len(nodes) != 1:
            raise ValueError('Expected exactly one matching element: ' + str(ident))
        node = nodes[0]
        before = edit.get('expect', {})
        if 'text' in before and ''.join(node.itertext()) != before['text']:
            raise ValueError('Text precondition failed: ' + ident)
        if any(node.get(key) != str(value) for key, value in before.get('attrs', {}).items()):
            raise ValueError('Geometry precondition failed: ' + ident)
        if not (before.get('attrs') or 'text' in before or 'image' in edit):
            raise ValueError('Supply expect.text or expect.attrs for every edit')
        if 'image' in edit:
            replaced = replace_image(root, paths[page], node, edit, patch_path.parent, files, reused_images)
            if any(replaced[0] is previous[0] for _, previous in replacements):
                raise ValueError('Supply one replacement per image')
            replacements.append((page, replaced))
        update_text(svg, node, edit)
        attrs = edit.get('attrs', {})
        set_attrs(svg, node, attrs)
        if attrs.keys() & {'viewBox', 'preserveAspectRatio', 'x', 'y', 'width', 'height'}:
            crops.setdefault(page, set()).add(node)
    previews, actual_images = {}, {}
    for page, svg in trees.items():
        validate_svg(svg, manifest['canvas'])
        if page in crops:
            check_crops(svg, crops[page])
        previews[page], actual_images[page] = page_preview(root, paths[page], svg, files)
        files[paths[page]] = E.tostring(svg, encoding='utf-8')
    if replacements:
        record_image_sources(root, trees, replacements, files)
    candidate = plan_files(root, manifest, request.get('plan'), patch_path.parent, actual_images, replacements, files)
    if candidate is not None:
        trials = validate_trials(candidate)
        for page, svg in trees.items():
            planned = candidate['slides'][page - 1]
            check_trial_fonts(svg, paths[page].parent, trials, planned['id'], planned.get('font_review', {}),
                              staged=files, slide_plan=planned, prefix=f'p{page}-')
            verify_svg_peers(svg, planned.get('type_peers'), page)
    result = {'pages': sorted(trees), 'files': [path.relative_to(root).as_posix() for path in files],
              'base_digest': manifest['build_digest'], 'reason': request.get('reason', '')}
    return PreparedRevision(root, request, files, reused_images, previews, result)


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def apply_prepared(root, revision, dry=False):
    root = Path(root).resolve()
    if root != revision.root:
        raise ValueError('Prepared patch belongs to a different project')
    if dry:
        return revision.result.copy()
    revisions = checked(root, 'revisions')
    revisions.mkdir(exist_ok=True)
    lock = revisions / '.apply.lock'
    with lock.open('x', encoding='utf-8'):
        pass
    try:
        current = verify_manifest(root)
        if current['build_digest'] != revision.result['base_digest']:
            raise ValueError('Project changed while preparing the patch')
        for path, expected in revision.reused_images.items():
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError('Reused project image changed while preparing the patch: ' + path.name)
        for path in revision.files:
            if path.parent == root / 'project/images' and path.exists():
                raise ValueError('Replacement destination appeared while preparing the patch: ' + path.name)
        backup = revisions / datetime.now().strftime('%Y%m%dT%H%M%S%f')
        backup.mkdir()
        paths = list(revision.files) + [root / name for name in ('build.json', 'preview.html', 'last-revision.json')]
        originals = {}
        for path in paths:
            if path.is_file():
                saved = backup / path.relative_to(root)
                saved.parent.mkdir(parents=True, exist_ok=True)
                saved.write_bytes(path.read_bytes())
                originals[path] = saved
        (backup / 'patch.json').write_bytes(json_bytes(revision.request))
        try:
            for path, data in revision.files.items():
                atomic_write(path, data)
            refresh(root)
            revision.result['new_digest'] = read(root / 'build.json')['build_digest']
            atomic_write(root / 'last-revision.json', json_bytes(revision.result))
        except Exception:
            for path in paths:
                if path in originals:
                    atomic_write(path, originals[path].read_bytes())
                elif path.is_file():
                    rejected = backup / 'rejected' / path.relative_to(root)
                    rejected.parent.mkdir(parents=True, exist_ok=True)
                    path.replace(rejected)
            raise
    finally:
        lock.unlink()
    return revision.result


def apply(root, patch, dry=False, *, expected_patch_sha256=None):
    revision = prepare(root, patch, expected_patch_sha256=expected_patch_sha256)
    return apply_prepared(root, revision, dry)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--patch', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    print(json.dumps(apply(args.out, args.patch, args.dry_run), ensure_ascii=False))
