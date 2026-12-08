"""Bind project-specific style judgments to inspected HTML screenshots."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from project_state import read, save, sha, digest, verify_manifest

PAIR_PROTOCOL = 'reference-pair-v1'


def paired_protocol(root):
    return read(root / 'project/style-profile.json').get('review_protocol') == PAIR_PROTOCOL


def crop_box(values, image, label):
    if not isinstance(values, (list, tuple)) or len(values) != 4 or any(type(n) is not int for n in values):
        raise ValueError(f'{label} needs four integer pixel coordinates: x, y, width, height')
    x, y, width, height = values
    if min(x, y) < 0 or min(width, height) <= 0 or x + width > image.width or y + height > image.height:
        raise ValueError(f'{label} must stay inside the source image ({image.width} × {image.height})')
    return x, y, x + width, y + height


def planned_regions(spec, desired, page, reference, candidate):
    rows = spec.get('regions') if isinstance(spec, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError('Provide a nonempty regions array')
    plan = []
    seen = set()
    for row in rows:
        target_id = row.get('target_id') if isinstance(row, dict) else None
        if not isinstance(target_id, str) or target_id not in desired or page not in desired[target_id]['pages']:
            raise ValueError(f'Region target must be a declared style target for page {page}: {target_id}')
        if target_id in seen:
            raise ValueError(f'Use one paired region per style target: {target_id}')
        seen.add(target_id)
        relationship = row.get('relationship')
        if not isinstance(relationship, str) or not relationship.strip():
            raise ValueError(f'Describe the relationship to inspect for {target_id}')
        ref_box = crop_box(row.get('reference'), reference, f'{target_id} reference region')
        output_box = crop_box(row.get('candidate'), candidate, f'{target_id} candidate region')
        plan.append(({
            'target_id': target_id,
            'relationship': relationship.strip(),
            'reference': row['reference'],
            'candidate': row['candidate'],
        }, ref_box, output_box))
    return plan


def png_bytes(image):
    buffer = BytesIO()
    image.save(buffer, format='PNG')
    return buffer.getvalue()


def comparison_board(images, size):
    from PIL import Image, ImageDraw
    width, height = size
    board = Image.new('RGB', (width * 2, height + 38), '#E4E2DE')
    draw = ImageDraw.Draw(board)
    for index, (label, image) in enumerate(zip(('REFERENCE', 'CURRENT'), images, strict=True)):
        x = index * width
        draw.text((x + 12, 12), label, (30, 30, 30))
        board.paste(image, (x + (width - image.width) // 2, 38 + (height - image.height) // 2))
    return board


def region_board(reference, candidate, ref_box, output_box):
    from PIL import Image
    crops = (reference.crop(ref_box), candidate.crop(output_box))
    # An equal fraction of each original canvas has the same apparent scale.
    # Fitting the crops independently would hide changes in relative size.
    widths = (reference.width, candidate.width)
    scale = min(width * min(540 / crop.width, 420 / crop.height)
                for width, crop in zip(widths, crops, strict=True))
    images = []
    for width, crop in zip(widths, crops, strict=True):
        size = tuple(max(1, round(length * scale / width)) for length in crop.size)
        images.append(crop.resize(size, Image.Resampling.LANCZOS))
    return comparison_board(images, (560, max(image.height for image in images) + 24))


def region_filename(page, index):
    return f'region-{page:02}-{index:02}.png'


def prepare_comparison(root, reference, page, crop=None, regions=None):
    """Create a private, equal-scale review board; never a slide asset."""
    from PIL import Image, ImageOps
    from revise_project import atomic_write, json_bytes

    desired, pages, _ = current(root)
    if page not in pages:
        raise ValueError('Choose a currently rendered representative page')
    reference_bytes = Path(reference).read_bytes()
    with Image.open(BytesIO(reference_bytes)) as original:
        ref = original.convert('RGB')
    if crop is not None:
        ref = ref.crop(crop_box(crop, ref, 'Reference crop'))
    screenshot = (root / f'screenshots/{page:02}.png').read_bytes()
    if sha256(screenshot).hexdigest() != pages[page]['screenshot_sha256']:
        raise ValueError('Style screenshot changed after render')
    with Image.open(BytesIO(screenshot)) as im:
        rendered = im.convert('RGB')
    plan = planned_regions(regions, desired, page, ref, rendered) if regions is not None else []

    width = 800
    height = max(1, round(width * rendered.height / rendered.width))
    fits = [ImageOps.contain(image, (width, height), Image.Resampling.LANCZOS) for image in (ref, rendered)]
    ref_blob = png_bytes(ref)
    pair_blob = png_bytes(comparison_board(fits, (width, height)))
    folder = root / 'style-comparisons'
    folder.mkdir(exist_ok=True)
    pair_path = folder / f'pair-{page:02}.png'
    evidence = {
        'page': page,
        'reference_sha256': sha256(ref_blob).hexdigest(),
        'pair_sha256': sha256(pair_blob).hexdigest(),
        'render_evidence': pages[page],
        'original_reference_sha256': sha256(reference_bytes).hexdigest(),
        'reference_crop': crop,
    }
    if plan:
        evidence['regions'] = []
        for index, (row, ref_box, output_box) in enumerate(plan, 1):
            filename = region_filename(page, index)
            data = png_bytes(region_board(ref, rendered, ref_box, output_box))
            atomic_write(folder / filename, data)
            evidence['regions'].append({**row, 'file': filename, 'sha256': sha256(data).hexdigest()})
    atomic_write(folder / f'reference-{page:02}.png', ref_blob)
    atomic_write(pair_path, pair_blob)
    # Publish the receipt last. Fingerprints come from the actual generated bytes.
    atomic_write(pair_path.with_suffix('.json'), json_bytes(evidence))
    return pair_path


def comparison_evidence(root,page,pages):
    folder=root/'style-comparisons';path=folder/f'pair-{page:02}.json'
    if not path.exists():
        raise ValueError('Create and inspect a reference comparison before recording style approval')
    evidence=read(path)
    try:
        valid = (
            evidence['page'] == page
            and evidence['render_evidence'] == pages[page]
            and evidence['reference_sha256'] == sha(folder / f'reference-{page:02}.png')
            and evidence['pair_sha256'] == sha(folder / f'pair-{page:02}.png')
        )
    except (KeyError,FileNotFoundError,TypeError):
        valid=False
    if not valid:
        raise ValueError('Reference comparison is stale or altered; rebuild and inspect it')
    regions = evidence.get('regions', [])
    if not isinstance(regions, list):
        raise ValueError('Reference comparison has invalid region evidence')
    for index, region in enumerate(regions, 1):
        filename = region_filename(page, index)
        image = folder / filename
        if not isinstance(region, dict) or region.get('file') != filename or not image.is_file() or region.get('sha256') != sha(image):
            raise ValueError(f'Region comparison is missing or altered ({filename}); rebuild and inspect it')
    return evidence


def validate_comparative_row(row):
    if not isinstance(row.get('reference_observation'),str) or len(row['reference_observation'].strip())<20:
        raise ValueError('Describe the reference relationship, not just the result')
    if row.get('status')=='adapted' and (not isinstance(row.get('adaptation_reason'),str) or len(row['adaptation_reason'].strip())<20):
        raise ValueError('Explain why the changed relationship fits the new content')
    gaps=row.get('remaining_gaps')
    if not isinstance(gaps,list) or any(not isinstance(s,str) or not s.strip() for s in gaps):
        raise ValueError('Record remaining reference-style gaps explicitly as a list')


def targets(profile):
    rows = profile.get('style_targets', [])
    if not rows:
        return {}
    if profile.get('reference_mode') not in ('single', 'synthesis', 'showcase'):
        raise ValueError('Style targets need reference_mode: single, synthesis or showcase')
    result = {}
    for row in rows:
        for key in ('id', 'reference', 'observable'):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError('Style target needs concrete ' + key)
        if row['id'] in result:
            raise ValueError('Duplicate style target: ' + row['id'])
        if not isinstance(row.get('pages'), list) or not row['pages'] or any(type(p) is not int or p < 1 for p in row['pages']):
            raise ValueError('Style target needs representative page numbers')
        result[row['id']] = row
    return result


def current(root):
    manifest = verify_manifest(root)
    profile = read(root / 'project/style-profile.json')
    desired = targets(profile)
    if not desired:
        return desired, {}, None
    report = read(root / 'preview-report.json')
    if report.get('status') != 'passed' or report.get('build_digest') != manifest['build_digest']:
        raise ValueError('Style review needs a current passing HTML render')
    pages = {}
    for row in report['pages']:
        p = row['page']
        actual = sha(root / f'screenshots/{p:02}.png')
        if actual != row['screenshot_sha256']:
            raise ValueError('Style screenshot changed after render')
        pages[p] = {'visual_digest':row['visual_digest'], 'screenshot_sha256':actual}
    for target in desired.values():
        if any(p not in pages for p in target['pages']):
            raise ValueError('Style target references a missing page')
    return desired, pages, digest(profile)


def record(root, supplied):
    desired, pages, profile_digest = current(root)
    if not desired:
        raise ValueError('Declare project-specific style targets first')
    records = supplied.get('targets', [])
    if len(records) != len(desired) or {r.get('id') for r in records} != set(desired):
        raise ValueError('Review every declared target exactly once')
    output = {'profile_digest':profile_digest, 'targets':[]}
    for row in records:
        target = desired[row['id']]
        if row.get('status') not in ('retained', 'adapted', 'failed'):
            raise ValueError('Target status must be retained, adapted or failed')
        if row.get('page') not in target['pages']:
            raise ValueError('Inspect a declared representative page for this target')
        if not isinstance(row.get('observation'), str) or len(row['observation'].strip()) < 20:
            raise ValueError('Record a concrete reference-to-result observation')
        extra={}
        if paired_protocol(root):
            validate_comparative_row(row)
            extra['comparison_evidence']=comparison_evidence(root,row['page'],pages)
        output['targets'].append({**row, 'evidence':pages[row['page']], **extra})
    # Replacing the assessment must not erase a known rejected page.
    from review_findings import add
    previous=read(root/'style-review.json') if (root/'style-review.json').exists() else {}
    for row in previous.get('targets',[])+output['targets']:
        if row.get('status')=='failed' or row.get('remaining_gaps'):
            issue='; '.join(row.get('remaining_gaps',[])) or row['observation']
            add(root,row['page'],'html',issue,'style-review',row['evidence']['screenshot_sha256'],
                key='style:'+row['id']+':'+row['evidence']['screenshot_sha256'])
    save(root / 'style-review.json', output)
    return output


def require(root):
    desired, pages, profile_digest = current(root)
    if not desired:
        return
    path = root / 'style-review.json'
    if not path.exists():
        raise ValueError('Inspect and record reference-style targets before export')
    review = read(path)
    if review.get('profile_digest') != profile_digest:
        raise ValueError('Style profile changed; inspect its current targets')
    records = review.get('targets', [])
    if len(records) != len(desired) or {r.get('id') for r in records} != set(desired):
        raise ValueError('Incomplete style review')
    for row in records:
        target = desired[row['id']]
        if row.get('status') not in ('retained', 'adapted'):
            raise ValueError('Unresolved style target: ' + row['id'])
        p = row.get('page')
        if p not in target['pages'] or row.get('evidence') != pages.get(p):
            raise ValueError('Style review is stale for target: ' + row['id'])
        if paired_protocol(root):
            validate_comparative_row(row)
            if row.get('comparison_evidence') != comparison_evidence(root,p,pages):
                raise ValueError('Style approval does not match the inspected comparison')
            if row['remaining_gaps']:
                raise ValueError('Unresolved reference-style gaps: ' + '; '.join(row['remaining_gaps']))
    from review_findings import require as require_findings
    require_findings(root,'html')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['record', 'check', 'compare'])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--file', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--page', type=int)
    parser.add_argument('--crop', type=int, nargs=4, metavar=('X','Y','W','H'))
    parser.add_argument('--regions', type=Path, help='Optional JSON specification for paired close-ups')
    args = parser.parse_args()
    if args.regions and args.action != 'compare':
        parser.error('--regions is only available with compare')
    if args.action == 'compare':
        if not args.reference or not args.page:
            parser.error('compare requires --reference and --page')
        regions = read(args.regions) if args.regions else None
        if args.regions and regions is None:
            parser.error('--regions needs a JSON object with a regions array')
        pair = prepare_comparison(args.out.resolve(), args.reference.resolve(), args.page, args.crop, regions)
        print(pair)
        if args.regions:
            for region in read(pair.with_suffix('.json'))['regions']:
                print(f"{region['target_id']} {pair.parent / region['file']}")
        raise SystemExit(0)
    if args.action == 'record':
        if not args.file:
            parser.error('record needs --file after actual comparison')
        record(args.out.resolve(), read(args.file))
    require(args.out.resolve())
    print('Style targets reviewed and current.')
