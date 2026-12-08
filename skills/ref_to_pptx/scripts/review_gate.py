"""Bind the agent's actual visual review to exact source, screenshots and exported PPTX."""
import argparse
import json
from math import ceil, floor
from pathlib import Path
import xml.etree.ElementTree as ET

from pilot_delivery import register as register_pilot, require as require_pilots
from grounded_images import PHOTO_AUTHOR_KEY, PHOTO_CHECK_KEY, review_rows as photo_review_rows
from native_data_review import native_requirements
from plan_project import verify_poster_copy
from reference_fidelity import REF_AUTHOR_KEY, REF_CHECK_KEY, compiled_rows
from poster_checklist import CHECKLIST_KEY, rows_for_slide
from production_policy import (DENSITY_PROTOCOL, POSTER_REVIEW_PROTOCOL, check_review_scope,
                               density_required, poster_review_applies)
from project_state import checked, digest, read, save, sha, verify_manifest
from review_evidence import (DENSITY_EVIDENCE_KEY, DENSITY_STATUSES, POSTER_AUTHOR_KEY, POSTER_CHECKS, POSTER_EVIDENCE_KEY, check_current_export,
                             REVIEW_CHECKLISTS, page_evidence, pending_pages, read_reviewer_file, save_observations,
                             verify_reviewer_file)
from review_findings import require as require_findings
from review_archive import DIRECTORY as REVIEW_HISTORY, markdown_history, require_latest
from verify_pptx import verify, verify_authored_content


def project_plan(root):
    plan_path = root / 'project/plan.json'
    return read(plan_path) if plan_path.exists() else {}


def evidence(root, stage):
    build = verify_manifest(root)
    rows = page_evidence(root, build, stage)
    plan = project_plan(root)
    production = plan.get('brief', {}).get('production') or {}
    slides = plan.get('slides', [])
    check_density = density_required(plan)
    check_posters = build.get('poster_review_protocol') == POSTER_REVIEW_PROTOCOL
    photo_base = (root / build['photo_plan_base']).resolve() if 'photo_plan_base' in build else None
    photos = photo_review_rows(plan, strict=True, base=photo_base) if build.get('photo_grounding_required') else {}
    ref_base, frozen = compiled_rows(root, plan)
    if ref_base is None and build.get('reference_fidelity_sha256'):
        raise ValueError('The compiled reference-fidelity proof is missing')
    if (check_density or check_posters or photos or frozen) and [slide['id'] for slide in slides] != [page['id'] for page in build['pages']]:
        raise ValueError('Page review requires the current plan to match the slide order')
    html_rows = page_evidence(root, build, 'html') if frozen and stage == 'ppt' else {}
    sequence = {page: row['screenshot_sha256'] for page, row in rows.items()} if html_rows and len(slides) > 1 else {}
    for number, slide in enumerate(slides, 1):
        design = slide.get('design', {})
        page = str(number)
        if stage == 'html' and production:
            rows[str(number)]['design_intent_digest'] = digest({'production': production, 'design': design})
        if check_density:
            rows[str(number)][DENSITY_EVIDENCE_KEY] = digest({
                'protocol': DENSITY_PROTOCOL, 'page_id': slide['id'], 'density': design['density'],
            })
        if slide['id'] in photos:
            rows[str(number)][PHOTO_CHECK_KEY] = photos[slide['id']]
            rows[str(number)][PHOTO_AUTHOR_KEY] = plan.get('content_intake', {}).get('author')
        relation_rows = {}
        for ident, row in frozen.get(slide['id'], {}).items():
            relation_rows[ident] = {**row, 'original': str(ref_base / row['original'])}
            if html_rows:
                relation_rows[ident]['html_sha256'] = html_rows[page]['screenshot_sha256']
        if sequence:
            neighbors = {str(other): sequence[str(other)] for other in (number - 1, number, number + 1) if str(other) in sequence}
            relation_rows['deck-variation'] = {'neighbor_screenshots': neighbors,
                'failure': 'The page loses its planned reading order, density or composition next to adjacent pages.'}
        if relation_rows:
            rows[page][REF_CHECK_KEY] = relation_rows
            rows[page][REF_AUTHOR_KEY] = plan['content_intake']['author']
        if check_posters and poster_review_applies(plan, slide):
            page_trials = {
                key: plan.get('font_trials', {}).get(key)
                for key in slide.get('font_review', {})
            }
            rows[str(number)][POSTER_EVIDENCE_KEY] = digest({
                'protocol': POSTER_REVIEW_PROTOCOL, 'page': slide,
                'font_trials': page_trials,
            })
            if 'poster_layout' in design:
                rows[str(number)][POSTER_AUTHOR_KEY] = plan.get('content_intake', {}).get('author')
            if build.get('poster_copy_checklist_required'):
                rows[str(number)][CHECKLIST_KEY] = rows_for_slide(plan, slide)
    return rows


def review_board(path, images, boxes, labels):
    from PIL import Image, ImageDraw, ImageOps

    width, height = 460, 350
    board = Image.new('RGB', (width * len(images), height + 34), '#E4E2DE')
    draw = ImageDraw.Draw(board)
    crops = []
    widths = []
    for filename, box in zip(images, boxes, strict=True):
        with Image.open(filename) as image:
            image = image.convert('RGB')
            widths.append(image.width)
            if box is not None:
                x, y, w, h = box
                image = image.crop((floor(x * image.width), floor(y * image.height),
                                    min(image.width, ceil((x + w) * image.width)), min(image.height, ceil((y + h) * image.height))))
            crops.append(image)
    if any(box is not None for box in boxes):
        scale = min(full * min((width - 16) / crop.width, (height - 8) / crop.height)
                    for full, crop in zip(widths, crops, strict=True))
        thumbs = [crop.resize(tuple(max(1, round(value * scale / full)) for value in crop.size), Image.Resampling.LANCZOS)
                  for full, crop in zip(widths, crops, strict=True)]
    else:
        thumbs = [ImageOps.contain(crop, (width - 16, height - 8), Image.Resampling.LANCZOS) for crop in crops]
    for index, (thumb, label) in enumerate(zip(thumbs, labels, strict=True)):
        left = index * width
        draw.text((left + 8, 10), label, fill='#181818')
        board.paste(thumb, (left + (width - thumb.width) // 2, 34 + (height - thumb.height) // 2))
    path.parent.mkdir(parents=True, exist_ok=True)
    from revise_project import atomic_write
    from style_review import png_bytes
    atomic_write(path, png_bytes(board))


def reference_comparisons(root, stage, page, proof, rows):
    folder = root / REVIEW_HISTORY / 'comparisons'
    rendered = root / 'screenshots' / f'{int(page):02}.png'
    written = set()
    for item in rows.values():
        if 'neighbor_screenshots' in item:
            neighbors = item['neighbor_screenshots']
            path = folder / f'{digest(neighbors)}-sequence.png'
            review_board(path, [root / 'ppt-render' / f'{int(p):02}.png' for p in neighbors],
                         [None] * len(neighbors), [f'PPTX {p}' for p in neighbors])
            item['comparison'] = str(path)
            continue
        images = [Path(item['original']), rendered]
        boxes = [item['reference_region'], item['output_region']]
        labels = ['REFERENCE', 'HTML']
        if stage == 'ppt':
            images.append(root / 'ppt-render' / f'{int(page):02}.png')
            boxes.append(item['output_region'])
            labels.append('PPTX')
        version = [stage, page, proof['screenshot_sha256'], item['original_sha256'], item.get('html_sha256')]
        for name, regions in (('comparison', boxes), ('whole_page', [None] * len(images))):
            path = folder / f'{digest([version, regions])}-{name}.png'
            if path not in written:
                review_board(path, images, regions, labels)
                written.add(path)
            item[name] = str(path)


def checklist(root, stage):
    """Prepare the independent review form before a reviewer sees the candidate."""
    form = {}
    for page, proof in evidence(root, stage).items():
        if not any(category in proof for category, _, _ in REVIEW_CHECKLISTS):
            continue
        form[page] = {'reviewer': '', 'observation': '', 'screenshot_sha256': proof['screenshot_sha256']}
        if POSTER_EVIDENCE_KEY in proof:
            form[page]['poster'] = {key: {'status': 'pending', 'observation': ''} for key in POSTER_CHECKS}
        for category, fingerprint_key, _ in REVIEW_CHECKLISTS:
            if category not in proof:
                continue
            form[page][fingerprint_key] = digest(proof[category])
            form[page][category] = {key: {**item, 'status': 'pending', 'observation': ''}
                                    for key, item in proof[category].items()}
            if category == REF_CHECK_KEY:
                reference_comparisons(root, stage, page, proof, form[page][category])
            for item in form[page][category].values():
                if 'expected_lines' in item:
                    item['observed_lines'] = None
        if DENSITY_EVIDENCE_KEY in proof:
            form[page]['density'] = {'status': 'pending', 'observation': ''}
    return form


def pending(root, stage):
    return pending_pages(root, stage, evidence(root, stage))


def require(root, stage):
    rows = evidence(root, stage)
    todo = pending_pages(root, stage, rows)
    if todo:
        density = (' Pages with a density plan also need a passing density observation.'
                   if any(DENSITY_EVIDENCE_KEY in rows[str(page)] for page in todo) else '')
        poster = (' Poster pages need passing composition, detail and roles observations via --file.'
                  if any(POSTER_EVIDENCE_KEY in rows[str(page)] for page in todo) else '')
        matrix = (' Every row of the current poster checklist must pass.'
                  if any(CHECKLIST_KEY in rows[str(page)] for page in todo) else '')
        photos = (' Grounded AI photo edits need a passing original-versus-render check.'
                  if any(PHOTO_CHECK_KEY in rows[str(page)] for page in todo) else '')
        reference = (' Every frozen reference relation needs an independent passing verdict.'
                     if any(REF_CHECK_KEY in rows[str(page)] for page in todo) else '')
        raise ValueError(f'Inspect and record {stage} pages {todo}. Each needs a current, page-specific observation.'
                         f'{density}{poster}{matrix}{photos}{reference}')
    build = read(root / 'build.json')
    if build.get('review_archive_required') or any(PHOTO_AUTHOR_KEY in row or REF_AUTHOR_KEY in row for row in rows.values()):
        saved = read(root / 'visual-review.json')[stage]
        for page, row in rows.items():
            if any(key in row for key in (POSTER_AUTHOR_KEY, PHOTO_AUTHOR_KEY, REF_AUTHOR_KEY)):
                archived = require_latest(root / REVIEW_HISTORY, stage, page, row, saved[page]['reviewer'])
                observed = {key: value for key, value in saved[page].items() if key != 'evidence'}
                if archived['artifacts']['observation'] != observed:
                    raise ValueError(f'The current {stage} observation for page {page} differs from the archived report')
                if REF_AUTHOR_KEY in row:
                    verify_reviewer_file(root, page, archived, observed)
    if build.get('poster_copy_checklist_required'):
        require_current_poster_outline(root, build)
    if stage == 'html' and not (root / 'project/reference-fidelity.json').is_file():
        from style_review import require as require_style
        require_style(root)
    require_findings(root, stage)


def record_observations(root, stage, observations, *, source=None, reviewer_sha256=None):
    save_observations(root, stage, evidence(root, stage), observations, source=source, reviewer_sha256=reviewer_sha256)


def record(root, stage, pages, note, *, density=None):
    check_review_scope(project_plan(root), pages)
    entry = note if density is None else {'observation': note, 'density': density}
    record_observations(root, stage, {str(page): entry for page in pages})


def require_current_poster_outline(root, build):
    for slide, page in zip(project_plan(root).get('slides', []), build['pages']):
        if (slide.get('design') or {}).get('poster_layout'):
            svg = ET.parse(checked(root, page['svg'])).getroot()
            verify_poster_copy(svg, slide, prefix=f"p{page['page']}-")


def verified_export(root):
    require(root, 'html')
    require(root, 'ppt')
    build = verify_manifest(root)
    exported = read(root / 'export-manifest.json')
    pptx = Path(exported['pptx'])
    native = native_requirements(root, build, explicit='native_data' in exported)
    check = verify(pptx, len(build['pages']), build['canvas'], native_requirements=native)
    if check['status'] != 'passed':
        raise ValueError('PPT package failed')
    check_current_export(pptx, exported, check)
    if check.get('native_data') != exported.get('native_data'):
        raise ValueError('The current PPTX native chart/table readback does not match the recorded export')
    verify_authored_content(root, build, check, pptx=pptx)
    require_current_poster_outline(root, build)
    return build, exported


def attach_review_history(root, build, report):
    if build.get('review_archive_required'):
        summary = root / 'review-history.md'
        summary.write_text(markdown_history(root / REVIEW_HISTORY), encoding='utf-8')
        report['review_history'] = summary.name


def finalize(root):
    build, exported = verified_export(root)
    report_path = root / 'delivery-report.json'
    try:
        pilots = None if build.get('reference_fidelity_sha256') else require_pilots(root, build, verified_export)
    except ValueError as error:
        if report_path.is_file() and read(report_path).get('pilot_reviews'):
            save(report_path, {'status': 'rejected', 'build_digest': build['build_digest'], 'pilot_error': str(error)})
        raise
    result = {
        'status': 'passed',
        'build_digest': build['build_digest'],
        'pptx': exported['pptx'],
        'pptx_sha256': exported['pptx_sha256'],
        'pages': len(build['pages']),
        'checks': [
            'HTML geometry, overlap, fonts', 'HTML visual review',
            'official PPT Master conversion', 'PPTX package integrity',
            'PPT text and notes readback', 'PPT rendered visual review',
        ],
        'review_digest': sha(root / 'visual-review.json'),
    }
    from delivery_scope import check as check_scope
    result['delivery_scope'] = check_scope(root, build)
    if density_required(project_plan(root)):
        result['checks'].append('Per-page density reviewed against HTML and PPT renders')
    if build.get('poster_review_protocol') == POSTER_REVIEW_PROTOCOL:
        result['checks'].append('Poster composition, close detail and type roles reviewed in HTML and PPT renders')
    if exported.get('native_data'):
        result['checks'].append('Editable PowerPoint chart and table data readback')
        result['native_data'] = exported['native_data']
    if build.get('reference_fidelity_sha256'):
        result['checks'].append('Frozen reference relations independently reviewed in current HTML and PPTX renders')
        result['workflow_sha256'] = build['workflow_sha256']
    elif read(root / 'project/style-profile.json').get('style_targets'):
        result['checks'].append('Reference-style target assessment')
        result['style_review_digest'] = sha(root / 'style-review.json')
    if pilots:
        result['checks'].append('Current reference-fidelity pilot for each applicable page family')
        result['pilot_reviews'] = pilots
    findings = root / 'review-findings.json'
    if findings.exists():
        result['findings_digest'] = sha(findings)
    attach_review_history(root, build, result)
    save(report_path, result)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['checklist', 'pending', 'record', 'finalize', 'finalize-preview', 'register-pilot', 'check-pilots'])
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--stage', choices=['html', 'ppt'], default='html')
    p.add_argument('--pages')
    p.add_argument('--observation')
    p.add_argument('--density-observation', help='Concrete density observation from the current page render')
    p.add_argument('--density-status', choices=DENSITY_STATUSES, help='Defaults to passed with a density observation')
    p.add_argument('--file', type=Path, help='JSON object with a separate visual observation for each inspected page')
    p.add_argument('--reviewer-sha256', help='SHA-256 independently supplied by the author of the original review file')
    p.add_argument('--output', type=Path, help='Save the checklist review form as local JSON')
    p.add_argument('--pilot-out', type=Path, help='Verified single-slide pilot project')
    p.add_argument('--rubric', type=Path, help='Schema-2 pilot scoring rubric')
    p.add_argument('--review', type=Path, help='Schema-2 pilot review of the rendered PPT')
    a = p.parse_args()
    root = a.out.resolve()
    if a.action == 'checklist':
        result = checklist(root, a.stage)
        if a.output:
            save(a.output, result)
            result = {'checklist': str(a.output), 'pages': list(result)}
    elif a.action == 'pending':
        result = {'stage': a.stage, 'needs_visual_review': pending(root, a.stage)}
    elif a.action == 'record':
        if a.file:
            if a.pages or a.observation or a.density_observation is not None or a.density_status:
                p.error('Use either --file or --pages and --observation with optional density arguments')
            raw = a.file.read_bytes()
            record_observations(root, a.stage, read_reviewer_file(raw), source=raw, reviewer_sha256=a.reviewer_sha256)
        elif a.pages and a.observation:
            if a.density_status and a.density_observation is None:
                p.error('--density-status needs --density-observation')
            density = (None if a.density_observation is None else
                       {'status': a.density_status or 'passed', 'observation': a.density_observation})
            record(root, a.stage, [int(x) for x in a.pages.split(',')], a.observation, density=density)
        else:
            p.error('record needs --file or --pages and --observation after actual inspection')
        result = {'needs_visual_review': pending(root, a.stage)}
    elif a.action == 'finalize-preview':
        require(root, 'html')
        build = verify_manifest(root)
        require_current_poster_outline(root, build)
        result = {
            'status': 'preview_verified', 'build_digest': build['build_digest'],
            'pages': len(build['pages']), 'html_sha256': sha(root / 'preview.html'), 'ppt_verified': False,
        }
        attach_review_history(root, build, result)
        save(root / 'preview-delivery-report.json', result)
    elif a.action == 'register-pilot':
        if not (a.pilot_out and a.rubric and a.review):
            p.error('register-pilot needs --pilot-out, --rubric and --review')
        result = register_pilot(root, verify_manifest(root), a.pilot_out.resolve(), a.rubric.resolve(),
                                a.review.resolve(), verified_export)
    elif a.action == 'check-pilots':
        result = {'status': 'passed', **require_pilots(root, verify_manifest(root), verified_export)}
    else:
        result = finalize(root)
    print(json.dumps(result, ensure_ascii=False))
