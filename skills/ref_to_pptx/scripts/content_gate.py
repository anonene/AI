"""Require a current content and page-plan review before a new presentation is rendered."""
import argparse
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

from production_policy import POSTER_STUDY_FIELDS, independent_reviewer, poster_review_applies
from grounded_images import review_rows as photo_review_rows
from poster_checklist import SCAN_ZONES, small_copy_groups
from reference_fidelity import enabled as fidelity_enabled, page_rows as fidelity_rows, source_report, unique_object
from review_archive import DIRECTORY as REVIEW_HISTORY, prerequisite_rounds, require_content as require_archived_review
from workflow_version import require_version


def fingerprint(plan):
    cleaned = {key: value for key, value in plan.items() if key != 'content_intake'}
    cleaned['brief'] = {key: value for key, value in plan['brief'].items() if key != 'pilot_review'}
    cleaned['assets'] = [
        {key: value for key, value in asset.items() if key != 'sha256'}
        for asset in plan.get('assets', [])
    ]
    encoded = json.dumps(cleaned, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(encoded).hexdigest()


def need_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{field} must identify a concrete, reviewed decision')


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def independent_review(review, stage, author, base=None, *, allow_returned=False):
    """Check declared separation and traceable evidence, not agent identity or actual viewing."""
    need_text(author, 'content_intake.author')
    if not independent_reviewer(review['reviewer'], author):
        raise ValueError(f'{stage} reviewer must differ from the declared author')
    minimum = review.get('minimum')
    if type(minimum) not in (int, float) or not math.isfinite(minimum) or not 0 < minimum <= 100:
        raise ValueError(f'{stage} needs an explicit positive minimum at most 100')

    items = review.get('items')
    if not isinstance(items, list) or not items:
        raise ValueError(f'{stage} needs scored items with weights and observed evidence')
    seen = set()
    scores, weights = [], []
    for number, item in enumerate(items, 1):
        field = f'{stage}.items[{number}]'
        if not isinstance(item, dict):
            raise ValueError(f'{field} must be an object')
        need_text(item.get('id'), field + '.id')
        ident = item['id'].strip()
        if ident in seen:
            raise ValueError(f'{stage} repeats item id: {ident}')
        seen.add(ident)
        score, weight = item.get('score'), item.get('weight')
        if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 5:
            raise ValueError(f'{field}.score must be a finite number from 0 to 5')
        if type(weight) not in (int, float) or not math.isfinite(weight) or weight <= 0:
            raise ValueError(f'{field}.weight must be a finite positive number')
        need_text(item.get('evidence'), field + '.evidence')
        critical = item.get('critical', False)
        if type(critical) is not bool:
            raise ValueError(f'{field}.critical must be true or false')
        if critical and score < 4 and not allow_returned:
            raise ValueError(f'{stage} critical item {ident} needs a score of at least 4')
        scores.append(score)
        weights.append(weight)

    # Normalize first to avoid overflow for otherwise valid large weights.
    scale = max(weights)
    normalized = [weight / scale for weight in weights]
    calculated = 20 * math.fsum(score * weight for score, weight in zip(scores, normalized)) / math.fsum(normalized)
    if not math.isclose(review['score'], calculated, rel_tol=0, abs_tol=0.005000001):
        raise ValueError(f'{stage} score must match its weighted items: {calculated:.2f}/100 (round to two decimals)')

    expected = review.get('receipt_sha256')
    if not isinstance(expected, str) or not re.fullmatch(r'[0-9a-f]{64}', expected):
        raise ValueError(f'{stage} needs a lowercase receipt_sha256 for its review file')
    if base is not None:
        # Relative paths use the plan directory; an explicit absolute work-record path is also valid.
        path = Path(review['receipt'])
        if not path.is_absolute():
            path = Path(base) / path
        try:
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as error:
            raise ValueError(f'{stage} receipt is not a readable review file: {path}') from error
        if actual != expected:
            raise ValueError(f'{stage} receipt changed since review: {path}')


def accepted_review(review, stage, *, protocol=None, author=None, base=None):
    if not isinstance(review, dict):
        raise ValueError(f"Independent {stage} review is required")
    need_text(review.get("reviewer"), stage + ".reviewer")
    total = review.get("score")
    minimum = review.get("minimum", 85)
    if type(total) not in (int, float) or type(minimum) not in (int, float) or not 0 <= minimum <= total <= 100 or review.get("issues") != []:
        raise ValueError(f"{stage} review did not clear its threshold or has unresolved issues")
    need_text(review.get("receipt"), stage + ".receipt")
    if protocol == 'independent-v1':
        independent_review(review, stage, author, base)


RESEARCH_SELECTION_PROTOCOL = 'research-selection-v1'
POSTER_DESIGN_MINIMUM = 500
POSTER_STUDY_MINIMUM = 500
POSTER_STUDY_ASPECT_MINIMUM = 60


def require_critical_items(review, ids):
    critical = {item['id'] for item in review.get('items', []) if item.get('critical') is True}
    if missing := ids - critical:
        raise ValueError('Independent review is missing required critical items: ' + ', '.join(sorted(missing)))


def check_fidelity_plan_review(plan, raw):
    """Bind the authored plan's recorded scores to the independent reviewer's current original."""
    try:
        report = json.loads(raw.lstrip('\ufeff'), object_pairs_hook=unique_object)
    except json.JSONDecodeError as error:
        raise ValueError('Independent page-plan needs the original structured JSON report') from error
    review = plan['content_intake']['plan_review']
    if (not isinstance(report, dict) or report.get('reviewer') != review['reviewer']
            or report.get('draft_sha256') != fingerprint(plan)
            or report.get('items') != review['items'] or report.get('issues') != review['issues']):
        raise ValueError('Independent page-plan verdict must match the current outline and unchanged original reviewer items')
    require_version(report.get('workflow_sha256'), label='page-plan reviewer report')


def require_fidelity_items(plan, rows):
    review = plan.get('content_intake', {}).get('plan_review')
    if not isinstance(review, dict):
        raise ValueError('The reference project needs an independent subagent page-plan review')
    require_critical_items(review, {
        f'reference-relation:{page}:{relation}' for page, items in rows.items() for relation in items
    })


def require_region(region, field, *, detail=False):
    if (not isinstance(region, list) or len(region) != 4
            or any(type(value) not in (int, float) or not 0 <= value <= 1 for value in region)):
        raise ValueError(f'{field} needs four normalized page coordinates')
    x, y, width, height = region
    if (not width or not height or x + width > 1 + 1e-9 or y + height > 1 + 1e-9
            or (detail and region == [0, 0, 1, 1])):
        raise ValueError(f'{field} must locate a nonempty region within the page')


def poster_reference_ids(plan):
    return {ref_id for slide in plan['slides'] if poster_review_applies(plan, slide)
            for ref_id in slide.get('reference_use', {}).get('pages', [])}


def reference_ids(plan):
    return {ref_id for slide in plan['slides'] for ref_id in slide.get('reference_use', {}).get('pages', [])}


LETTERING_FIELDS = (
    ('sample', '可读字样或辨识范围'), ('role', '阅读职责'), ('anchor', '落位和对齐对象'),
    ('font_mix', '字体搭配及判断依据'), ('direction', '方向、行款及基线'),
    ('tracking', '字距'), ('leading', '行距或列距'), ('group_gap', '与相邻字组的间距'),
    ('relationship', '主次及与图像、色界或遮挡的关系'),
)
LETTERING_STYLE_FIELDS = (
    ('part', '可定位的字、行或字串'), ('font', '可见字体特点或确认依据'),
    ('weight', '字重与笔画反差'), ('width', '字面宽窄'), ('shape', '字形及局部变形'),
    ('size', '字号或相对尺度'), ('ink', '颜色及明暗对比'),
)


def lettering_lines(study):
    if study.get('lettering_absence'):
        return ['', '**原页可见文字** ' + study['lettering_absence']]
    if not study.get('lettering'):
        return []
    lines = ['', '#### 原页文字逐组拆解', '']
    for group in study['lettering']:
        region = ', '.join(str(value) for value in group['region'])
        count = group['font_count'] if group['font_count'] is not None else '未能确认'
        lines.append(f"- **{group['id']}** [{region}]。可见样式 {len(group['styles'])} 种，字体种数 {count}。")
        lines.extend(f'  - {label}。{group[key]}' for key, label in LETTERING_FIELDS)
        if 'requires_artwork' in group:
            choice = '独立艺术字' if group['requires_artwork'] else '可用字体实现'
            lines.append(f"  - 字形实现判断。{choice}。{group['artwork_basis']}")
        if group.get('small_copy') is True:
            count = group['small_copy_lines']
            lines.append(f"  - 原稿小字行列数。{count if count is not None else '原图不足以精确确认'}。")
        for style in group['styles']:
            description = '。'.join(f'{label} {style[key]}' for key, label in LETTERING_STYLE_FIELDS)
            lines.append(f'  - {description}')
        lines.append('')
    return lines[:-1]


def poster_study_lines(ref_id, locator, study):
    labels = dict(POSTER_STUDY_FIELDS)
    lines = [f'### {ref_id}（{locator}）', '']
    for key, label in POSTER_STUDY_FIELDS:
        lines += [f'**{label}** {study[key]}', '']
    for detail in study['details']:
        region = ', '.join(str(value) for value in detail['region'])
        heading = detail['id']
        if isinstance(detail.get('aspect'), str) and detail['aspect'] in labels:
            heading = f"{heading}｜{labels[detail['aspect']]}"
        lines.append(f"- **{heading}** [{region}]。{detail['observed']}。{detail['effect']}")
    lines.extend(lettering_lines(study))
    return lines


def observation_sentences(texts):
    return {''.join(c for c in sentence.casefold() if c.isalnum())
            for text in texts for sentence in re.split(r'(?<!\d)\.|\.(?!\d)|[。！？!?；;\n]+', text)} - {''}


def poster_lettering(study, field, *, artwork_policy=False, checklist=False):
    groups = study.get('lettering')
    absence = study.get('lettering_absence')
    if not isinstance(groups, list):
        raise ValueError(f'{field}.lettering needs a separate localized analysis of each significant text group')
    if not groups:
        need_text(absence, f'{field}.lettering_absence with the areas checked')
        return {}
    if absence is not None:
        raise ValueError(f'{field} lists visible lettering and cannot declare it absent')
    observations = {}
    seen = {}
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError(f'{field}.lettering must contain one object per located text group')
        ident = group.get('id')
        need_text(ident, f'{field}.lettering.id')
        label = f'{field}.lettering.{ident}'
        if ident in observations:
            raise ValueError(f'{label} repeats a text group ID')
        require_region(group.get('region'), f'{label}.region', detail=True)
        for key, _ in LETTERING_FIELDS:
            need_text(group.get(key), f'{label}.{key}')
        if checklist:
            if type(group.get('small_copy')) is not bool:
                raise ValueError(f'{label}.small_copy must identify whether this is an original small-copy group')
            if group['small_copy']:
                count = group.get('small_copy_lines')
                if 'small_copy_lines' not in group or (count is not None and (type(count) is not int or count < 1)):
                    raise ValueError(f'{label}.small_copy_lines needs the original line or column count, or null if indeterminate')
        if artwork_policy or 'requires_artwork' in group:
            if type(group.get('requires_artwork')) is not bool:
                raise ValueError(f'{label}.requires_artwork must distinguish custom glyph work from a reproducible font')
            need_text(group.get('artwork_basis'), f'{label}.artwork_basis (the actual glyph or layout relationship)')
        styles = group.get('styles')
        if not isinstance(styles, list) or not styles:
            raise ValueError(f'{label}.styles needs actual letterforms, separated where the font or treatment changes')
        count = group.get('font_count')
        if 'font_count' not in group or (count is not None and (type(count) is not int or not 1 <= count <= len(styles))):
            raise ValueError(f'{label}.font_count must be supported by the styles, or null if it cannot be confirmed')
        parts = set()
        for number, style in enumerate(styles, 1):
            if not isinstance(style, dict):
                raise ValueError(f'{label}.styles[{number}] must describe an actual subset of this group')
            for key, _ in LETTERING_STYLE_FIELDS:
                need_text(style.get(key), f'{label}.styles[{number}].{key}')
            part = style['part'].strip().casefold()
            if part in parts:
                raise ValueError(f'{label} repeats a lettering style location')
            parts.add(part)
        observations[ident] = [group[key] for key, _ in LETTERING_FIELDS if key != 'sample']
        if 'artwork_basis' in group:
            observations[ident].append(group['artwork_basis'])
        observations[ident].extend(style[key] for style in styles for key, _ in LETTERING_STYLE_FIELDS if key != 'part')
        signature = frozenset(observation_sentences(observations[ident]))
        if signature in seen:
            raise ValueError(f'{label} repeats the observations for text group {seen[signature]}')
        seen[signature] = ident
    return observations


def require_small_copy_scan(plan, ref_id, review):
    field = f'reference_study.small_copy_scan.{ref_id}'
    sweeps = review.get('small_copy_scan')
    scan = sweeps.get(ref_id) if isinstance(sweeps, dict) else None
    if not isinstance(scan, dict) or set(scan) != set(SCAN_ZONES):
        raise ValueError(f'{field} needs independent observations for all five original-page zones')
    required = set(small_copy_groups(plan, ref_id))
    found, observations = set(), set()
    for zone in SCAN_ZONES:
        row = scan[zone]
        ids = row.get('groups') if isinstance(row, dict) else None
        if not isinstance(ids, list) or any(not isinstance(ident, str) or ident not in required for ident in ids):
            raise ValueError(f'{field}.{zone}.groups must cite the original small-copy inventory')
        need_text(row.get('observation'), f'{field}.{zone}.observation')
        note = frozenset(observation_sentences([row['observation']]))
        if not note or note in observations:
            raise ValueError(f'{field}.{zone} needs its own concrete original-page observation')
        observations.add(note)
        found.update(ids)
    if found != required:
        raise ValueError(f'{field} misses original small-copy groups: {sorted(required - found)}')
    require_critical_items(review['review'], {f'poster-small-copy-inventory:{ref_id}'})


def require_poster_studies(plan, reference_review, *, deep=False, lettering=False, artwork_policy=False,
                           checklist=False, markdown=None):
    used = poster_reference_ids(plan)
    if not used:
        return
    catalogue = plan.get('reference_selection', {})
    studies = catalogue.get('poster_studies')
    checks = reference_review.get('poster_checks')
    if (not isinstance(studies, dict) or not used <= studies.keys()
            or not studies.keys() <= catalogue.get('pages', {}).keys()):
        raise ValueError(f'Fully analyse each used poster in reference_selection.poster_studies: {sorted(used)}')
    if not isinstance(checks, dict) or not used <= checks.keys():
        raise ValueError('Reference review needs poster_checks for each used original poster')
    aspects = dict(POSTER_STUDY_FIELDS)
    review_items = ({f'poster-study:{ref_id}:{aspect}' for ref_id in used for aspect in aspects}
                    if deep else {f'poster-study:{ref_id}' for ref_id in used})
    require_critical_items(reference_review['review'], review_items)
    for ref_id in sorted(studies):
        source = studies[ref_id]
        field = f'poster_studies.{ref_id}'
        if not isinstance(source, dict):
            raise ValueError(f'{field} needs its own original-page study')
        for key in aspects:
            need_text(source.get(key), f'{field}.{key}')
        details = source.get('details')
        if not isinstance(details, list) or not details:
            raise ValueError(f'{field} needs located details that affect the design')
        ids = set()
        evidence = {key: [] for key in aspects}
        for detail in details:
            if not isinstance(detail, dict):
                raise ValueError(f'{field}.details must contain objects')
            ident = detail.get('id')
            need_text(ident, f'{field}.details.id')
            if ident in ids:
                raise ValueError(f'{field} repeats detail ID: {ident}')
            ids.add(ident)
            require_region(detail.get('region'), f'{field}.{ident}.region', detail=True)
            for key in ('observed', 'effect'):
                need_text(detail.get(key), f'{field}.{ident}.{key}')
            if deep and ref_id in used:
                aspect = detail.get('aspect')
                if not isinstance(aspect, str) or aspect not in aspects:
                    raise ValueError(f'{field}.{ident}.aspect must name one of {list(aspects)}')
                _, _, width, height = detail['region']
                if width * height > .75:
                    raise ValueError(f'{field}.{ident}.region must show a local detail rather than nearly the whole original')
                evidence[aspect].append(detail['observed'])
        if ref_id not in used:
            continue
        groups = (poster_lettering(source, field, artwork_policy=artwork_policy, checklist=checklist)
                  if lettering or 'lettering' in source else {})
        if checklist:
            require_small_copy_scan(plan, ref_id, reference_review)
        if overlap := ids.intersection(groups):
            raise ValueError(f'{field} needs unique IDs for text groups and other details: {sorted(overlap)}')
        require_critical_items(reference_review['review'], {f'poster-lettering:{ref_id}:{ident}' for ident in groups})
        review = checks[ref_id]
        if not isinstance(review, dict) or review.keys() != ids | groups.keys():
            raise ValueError(f'{field} needs a review observation for each located detail and text group')
        for ident, observation in review.items():
            need_text(observation, f'{field}.poster_checks.{ident}')
        if deep:
            for aspect, observations in evidence.items():
                if not observations:
                    raise ValueError(f'{field}.{aspect} needs a located observation of its own')
            by_aspect = {aspect: observation_sentences([source[aspect], *observations])
                         for aspect, observations in evidence.items()}
            by_aspect['typography'].update(observation_sentences(text for group in groups.values() for text in group))
            sentence_uses = Counter(sentence for sentences in by_aspect.values() for sentence in sentences)
            length = sum(map(len, sentence_uses))
            if length < POSTER_STUDY_MINIMUM:
                raise ValueError(f'{field} needs at least {POSTER_STUDY_MINIMUM} characters of distinct original observations '
                                 f'({length} recorded), excluding coordinates, repeated sentences and planned adaptations')
            for aspect, sentences in by_aspect.items():
                if sum(len(sentence) for sentence in sentences if sentence_uses[sentence] == 1) < POSTER_STUDY_ASPECT_MINIMUM:
                    raise ValueError(f'{field}.{aspect} needs at least {POSTER_STUDY_ASPECT_MINIMUM} characters of its own '
                                     'original observations')
            review_notes = {ident: frozenset(observation_sentences([note])) for ident, note in review.items()}
            if len(set(review_notes.values())) != len(review) or not all(review_notes.values()):
                raise ValueError(f'{field} needs distinct visual review notes for the located observations')
            for detail in details:
                if review_notes[detail['id']] == observation_sentences([detail['observed']]):
                    raise ValueError(f"{field}.poster_checks.{detail['id']} must record the reviewer's own visual check")
            for ident, observations in groups.items():
                if review_notes[ident] <= observation_sentences(observations):
                    raise ValueError(f"{field}.poster_checks.{ident} must record the reviewer's own check of this text group")
            if markdown is not None:
                expected = '\n'.join(poster_study_lines(ref_id, catalogue['pages'][ref_id], source)).replace('\r\n', '\n')
                if expected not in markdown:
                    raise ValueError(f'{field} is missing from the saved reference-study Markdown; render it before review')


def require_reference_study(plan, review_options, *, deep=False, all_pages=False, lettering=False, artwork_policy=False,
                            checklist=False):
    study = plan['content_intake'].get('reference_study', {})
    accepted_review(study.get('review'), 'reference-study', **review_options)
    need_text(study.get('file'), 'reference_study.file')
    markdown = None
    if (base := review_options['base']) is not None:
        saved = (base / study['file']).read_bytes()
        if hashlib.sha256(saved).hexdigest() != study.get('sha256'):
            raise ValueError('The reference study changed since the plan review')
        if deep and poster_reference_ids(plan):
            markdown = saved.decode('utf-8-sig').replace('\r\n', '\n')
    if deep or 'poster_studies' in plan['reference_selection']:
        require_poster_studies(plan, study, deep=deep, lettering=lettering, artwork_policy=artwork_policy,
                               checklist=checklist, markdown=markdown)
    if all_pages:
        catalogue = plan['reference_selection']
        used = reference_ids(plan)
        required = set(catalogue.get('user_references', ()))
        if required - used:
            raise ValueError('Map each user-required reference page to the review roster before designing')
        ordinary = used - poster_reference_ids(plan)
        observations = catalogue.get('observations', {})
        for ref_id in sorted(ordinary):
            need_text(observations.get(ref_id), f'reference_selection.observations.{ref_id}')
        require_critical_items(study['review'], {f'reference-page:{ref_id}' for ref_id in ordinary})


def require_reviewed_reference(plan, base, archive):
    intake = plan.get('content_intake', {})
    if intake.get('review_protocol') != 'independent-v1':
        raise ValueError('The original study needs independent subagent review')
    require_reference_study(plan, {'protocol': 'independent-v1', 'author': intake.get('author'), 'base': base},
                            deep=True, all_pages=True, lettering=True, artwork_policy=True, checklist=True)
    if fidelity_enabled(plan):
        source_report(plan, base)
    return require_archived_review(archive, plan, 'reference-study')


def require_poster_type(plan, slide, review, *, checklist=False, plan_review=None):
    ref_ids = set((slide.get('reference_use') or {}).get('pages', []))
    if not ref_ids or not poster_review_applies(plan, slide):
        return
    label = f"{slide['id']} poster small type"
    catalogue = (plan.get('reference_selection') or {}).get('pages', {})
    if not ref_ids <= catalogue.keys():
        raise ValueError(f'{label} needs located source pages in reference_selection')
    sources = (slide.get('design') or {}).get('poster_type')
    if not isinstance(sources, dict) or sources.keys() != ref_ids:
        raise ValueError(f'{label} needs design.poster_type for each used reference {sorted(ref_ids)}')
    checks = review.get('poster_type_checks')
    if not isinstance(checks, dict) or checks.keys() != ref_ids:
        raise ValueError(f'{label} needs an inspected poster_type_checks entry for each used reference')
    for ref_id, source in sources.items():
        field = f'{label} {ref_id}'
        if not isinstance(source, dict) or not isinstance(source.get('groups'), list):
            raise ValueError(f'{field} needs a list of observed groups')
        groups, group_ids = source['groups'], set()
        original = small_copy_groups(plan, ref_id) if checklist else {}
        required = set(original)
        used_placements = set()
        if not groups:
            need_text(source.get('none_visible'), f'{field}.none_visible')
            group_ids.add('none-visible')
        for group in groups:
            if not isinstance(group, dict):
                raise ValueError(f'{field} group must be an object')
            ident = group.get('id')
            need_text(ident, f'{field}.id')
            if ident in group_ids or ident == 'none-visible':
                raise ValueError(f'{field} has a duplicate or reserved group ID: {ident}')
            group_ids.add(ident)
            item = f'{field}.{ident}'
            if checklist and ident not in required:
                raise ValueError(f'{field} must account for each group in the reviewed original, expected {sorted(required)}')
            require_region(group.get('region'), f'{item}.region', detail=True)
            for key in ('role', 'traits', 'layout', 'anchor', 'treatment'):
                need_text(group.get(key), f'{item}.{key}')
            copy = group.get('copy')
            if (not isinstance(copy, list) or any(type(i) is not int or not 1 <= i <= len(slide['content']) for i in copy)
                    or len(set(copy)) != len(copy)):
                raise ValueError(f'{item}.copy must cite distinct planned text entries')
            if copy:
                for key in ('target', 'failure'):
                    need_text(group.get(key), f'{item}.{key}')
                if checklist:
                    if type(group.get('lines')) is not int or group['lines'] < 1:
                        raise ValueError(f'{item}.lines needs the planned number of lines or columns')
                    original_lines = original[ident]['small_copy_lines']
                    if original_lines is not None and group['lines'] < original_lines:
                        need_text(group.get('compression_reason'), f'{item}.compression_reason for reducing original lines or columns')
                    require_critical_items(plan_review, {f"poster-small-copy-plan:{slide['id']}:{ref_id}:{ident}"})
                    placements = {text['id'] for text in slide['design']['poster_layout']['text']
                                  if set(copy).intersection(text['copy'])}
                    if placements & used_placements:
                        raise ValueError(f'{item} cannot merge distinct original small-copy groups into one planned text group')
                    used_placements.update(placements)
            else:
                need_text(group.get('omission_reason'), f'{item}.omission_reason')
                if checklist:
                    require_critical_items(plan_review, {f"poster-small-copy-omission:{slide['id']}:{ref_id}:{ident}"})
        if checklist and group_ids != (required or {'none-visible'}):
            raise ValueError(f'{field} must account for each group in the reviewed original, expected {sorted(required)}')
        observed = checks[ref_id]
        if not isinstance(observed, dict) or observed.keys() != group_ids:
            raise ValueError(f'{field} needs a separate review observation for each original group or the empty reference')
        for ident, observation in observed.items():
            need_text(observation, f'{field}.poster_type_checks.{ident}')


def require_lettering_routes(plan, slide, review):
    layout = slide['design']['poster_layout']
    studies = (plan.get('reference_selection') or {}).get('poster_studies', {})
    required = {f'{ref}:{group["id"]}' for ref in slide.get('reference_use', {}).get('pages', [])
                for group in studies.get(ref, {}).get('lettering', []) if group.get('requires_artwork') is True}
    label = f"{slide['id']}.design.poster_layout"
    artwork = set()
    native = set()
    for group in layout['text']:
        refs = group.get('artwork_sources', [])
        if not isinstance(refs, list) or any(not isinstance(ref, str) or ref not in required for ref in refs):
            raise ValueError(f"{label}.text.{group['id']}.artwork_sources must name used reference groups requiring artwork")
        (artwork if group.get('artwork_trial') else native).update(refs)
    exceptions = layout.get('artwork_exceptions', {})
    if not isinstance(exceptions, dict) or not exceptions.keys() <= required or artwork & exceptions.keys():
        raise ValueError(f'{label}.artwork_exceptions must identify only reference groups without a planned artwork layer')
    for ref, row in exceptions.items():
        if not isinstance(row, dict) or row.get('mode') not in ('editable-text', 'out-of-scope'):
            raise ValueError(f'{label}.artwork_exceptions.{ref} needs an explicit text editability requirement or narrower reference scope')
        if (ref in native) != (row['mode'] == 'editable-text'):
            raise ValueError(f'{label}.artwork_exceptions.{ref} must agree with the actual planned text group')
        need_text(row.get('basis'), f'{label}.artwork_exceptions.{ref}.basis')
    if missing := required - artwork - exceptions.keys():
        raise ValueError(f'{label} must plan an independent artwork layer for these custom reference groups: {sorted(missing)}')
    if native - exceptions.keys():
        raise ValueError(f'{label} cannot replace planned custom artwork with ordinary editable text')
    if exceptions:
        require_critical_items(review, {f"poster-artwork-exception:{slide['id']}:{ref}" for ref in exceptions})


def require_poster_layout(slide):
    label = f"{slide['id']}.design.poster_layout"
    layout = (slide.get('design') or {}).get('poster_layout')
    if not isinstance(layout, dict):
        raise ValueError(f'{label} needs an element-by-element placement plan before the pilot')
    page_fields = ('background', 'layers', 'basis', 'failure')
    for key in page_fields:
        need_text(layout.get(key), f'{label}.{key}')
    explanations = [layout[key] for key in page_fields]
    explanations.extend(slide['design'].get(key, '') for key in (
        'visual_hierarchy', 'typography', 'image_treatment', 'style_continuity', 'composition_reason',
    ))
    groups = layout.get('text')
    if not isinstance(groups, list) or not groups:
        raise ValueError(f'{label}.text needs actual text groups and placements')
    ids, used_copy = set(), []
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError(f'{label}.text must contain objects')
        ident = group.get('id')
        need_text(ident, f'{label}.text.id')
        if ident in ids:
            raise ValueError(f'{label}.text repeats a text group: {ident}')
        ids.add(ident)
        field = f'{label}.text.{ident}'
        require_region(group.get('region'), f'{field}.region')
        for key in ('role', 'font', 'font_reason', 'setting', 'anchor', 'basis'):
            need_text(group.get(key), f'{field}.{key}')
        if 'artwork_trial' in group:
            need_text(group['artwork_trial'], f'{field}.artwork_trial (an independent title lettering layer)')
        explanations.extend(group[key] for key in ('font_reason', 'setting', 'anchor', 'basis'))
        copy = group.get('copy')
        if not isinstance(copy, list) or not copy or any(type(i) is not int for i in copy):
            raise ValueError(f'{field}.copy needs the exact planned text entries')
        used_copy.extend(copy)
    if sorted(used_copy) != list(range(1, len(slide['content']) + 1)):
        raise ValueError(f'{label}.text must place every planned text entry exactly once')

    visuals = layout.get('visuals')
    if not isinstance(visuals, list):
        raise ValueError(f'{label}.visuals needs a placement list')
    used_visuals = []
    for row in visuals:
        if not isinstance(row, dict) or type(row.get('visual')) is not int:
            raise ValueError(f'{label}.visuals must cite planned visual entries')
        field = f'{label}.visuals.{row["visual"]}'
        used_visuals.append(row['visual'])
        require_region(row.get('region'), f'{field}.region')
        for key in ('treatment', 'anchor', 'basis'):
            need_text(row.get(key), f'{field}.{key}')
            explanations.append(row[key])
    if sorted(used_visuals) != list(range(1, len(slide['visuals']) + 1)):
        raise ValueError(f'{label}.visuals must place every planned visual exactly once')
    paragraphs = {''.join(c for c in paragraph.casefold() if c.isalnum())
                  for text in explanations for paragraph in re.split(r'\n\s*\n', text)}
    length = sum(map(len, paragraphs))
    if length < POSTER_DESIGN_MINIMUM:
        raise ValueError(f'{label} needs at least {POSTER_DESIGN_MINIMUM} characters of distinct design explanation '
                         f'({length} recorded), excluding copy, coordinate fields and repeated paragraphs')


def require_research_selection(slide, sections, used_sections):
    label = f"{slide['id']} research selection"
    selection = slide.get('research_selection')
    if not isinstance(selection, dict):
        raise ValueError(f'{label} must record what was selected and what was kept in reserve')
    need_text(selection.get('screen_treatment'), f'{label}.screen_treatment')
    seen = set()
    for group, allowed in (('selected', used_sections), ('reserve', sections)):
        entries = selection.get(group)
        if not isinstance(entries, list) or (group == 'selected' and not entries):
            raise ValueError(f'{label}.{group} needs a list of evidence items')
        if group == 'reserve' and not entries:
            need_text(selection.get('scope_limit'), f'{label}.scope_limit')
        for entry in entries:
            if not isinstance(entry, dict) or not isinstance(entry.get('section'), str) or entry['section'] not in allowed:
                raise ValueError(f'{label}.{group} must locate an available article section')
            detail = entry.get('detail')
            need_text(detail, f'{label}.{group}.detail')
            key = ' '.join(detail.casefold().split())
            if key in seen:
                raise ValueError(f'{label} repeats an evidence item')
            seen.add(key)
            if group == 'reserve':
                need_text(entry.get('reason'), f'{label}.reserve.reason')


def substantive_sections(article):
    article = re.sub(r'(?ms)^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]{0,3}\1[ \t]*$|\Z)', '', article)
    headings = list(re.finditer(r'^(#{1,6})[ \t]+(.+?)[ \t]*$', article, re.M))
    table_separator = r'^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+\|?\s*$'
    names = set()
    for number, heading in enumerate(headings):
        end = next((later.start() for later in headings[number + 1:]
                    if len(later[1]) <= len(heading[1])), len(article))
        for paragraph in re.split(r'\n[ \t]*\n', article[heading.end():end]):
            lines = paragraph.strip().splitlines()
            if not lines or any(re.fullmatch(table_separator, line) for line in lines):
                continue
            opening = re.sub(r'^\s*(?:\[[^\]]+\]\([^\)]+\)\s*)+', '', lines[0])
            if not opening or re.match(r'^\s*(?:[|#>\[!`]|[-*+]\s|\d+[.)]\s)', opening):
                continue
            names.add(heading[2].strip())
            break
    return names


def require(plan, base=None, *, for_new_build=False, poster_study_depth=False, poster_lettering_required=False,
            poster_artwork_required=False, poster_copy_checklist_required=False, photo_policy=False, photo_base=None,
            archive=None):
    receipt = plan.get('content_intake')
    if not isinstance(receipt, dict) or receipt.get('schema') != 1:
        raise ValueError('Complete the source and page-plan review before authoring (see content-intake.md)')
    if receipt.get('draft_sha256') != fingerprint(plan):
        raise ValueError('Content and page-plan review is stale; recheck the changed draft')
    protocol = receipt.get('review_protocol')
    if protocol not in (None, 'independent-v1'):
        raise ValueError('Unknown content review protocol: ' + str(protocol))
    if archive is None and for_new_build and base is not None and protocol == 'independent-v1':
        archive = base / REVIEW_HISTORY
    strict_posters = {slide['id'] for slide in plan['slides'] if poster_review_applies(plan, slide)
                      and (for_new_build or poster_study_depth or 'poster_layout' in (slide.get('design') or {}))}
    if strict_posters and protocol != 'independent-v1':
        raise ValueError('New poster work needs independent subagent review before the pilot')
    if (for_new_build or archive is not None) and reference_ids(plan) and protocol != 'independent-v1':
        raise ValueError('Reference-led work needs independent subagent review of all used source pages before design')
    photo_rows = photo_review_rows(plan, strict=True, base=photo_base or base) if for_new_build or photo_policy else {}
    if photo_rows and protocol != 'independent-v1':
        raise ValueError('AI edits of real photographs need an independent review of the selected original and edit scope')
    review_options = {'protocol': protocol, 'author': receipt.get('author'), 'base': base}
    accepted_review(receipt.get('plan_review'), 'page-plan', **review_options)
    if photo_rows:
        require_critical_items(receipt['plan_review'], {f'photo-base:{page}:{key.removesuffix(":identity")}'
                               for page, rows in photo_rows.items() for key in rows if key.endswith(':identity')})
    if strict_posters:
        require_critical_items(receipt['plan_review'], {f'poster-page:{ident}' for ident in strict_posters})
    if fidelity_enabled(plan) and for_new_build:
        require_fidelity_items(plan, fidelity_rows(plan, source_report(plan, base, partial=True)))
    basis = receipt.get('basis', {})
    kind = basis.get('kind')
    if kind not in ('research', 'supplied', 'creative'):
        raise ValueError('Record the actual content basis for the presentation')
    if plan['brief']['input_mode'] == 'broad_brief' and kind == 'creative':
        if any(s.get('page_style', {}).get('family') in receipt.get('information_families', [])
               for s in plan['slides']):
            raise ValueError('A substantive information page needs researched or supplied material')
    sections = basis.get('sections', {})
    if not isinstance(sections, dict):
        raise ValueError('Content basis sections need heading and source locators')
    research_prose = None
    factual_poster_ids = {slide['id'] for slide in plan['slides'] if slide['id'] in strict_posters
                          and (slide['sources'] or slide.get('claim_evidence'))}
    if kind == 'supplied' and factual_poster_ids:
        need_text(basis.get('file'), 'basis.file for supplied factual poster content')
        if not re.fullmatch(r'[0-9a-f]{64}', str(basis.get('sha256', ''))):
            raise ValueError('Bind the supplied content draft used by the factual posters')
        if base is not None and hashlib.sha256((base / basis['file']).read_bytes()).hexdigest() != basis['sha256']:
            raise ValueError('The supplied poster content changed since the content review')
    if kind == 'research':
        accepted_review(receipt.get('research_review'), 'research', **review_options)
        factual_pages = {f'poster-research:{ident}' for ident in factual_poster_ids}
        if factual_pages:
            require_critical_items(receipt['research_review'], factual_pages)
        need_text(basis.get('file'), 'basis.file')
        if not sections or not re.fullmatch(r'[0-9a-f]{64}', str(basis.get('sha256', ''))):
            raise ValueError('Bind the saved research article and name its usable sections')
        if base is not None:
            article = (base / basis['file']).resolve()
            saved = article.read_bytes()
            if hashlib.sha256(saved).hexdigest() != basis['sha256']:
                raise ValueError('The research article has changed since the content review')
            article_text = saved.decode('utf-8-sig')
            headings = set(re.findall(r'^#{1,6} +(.+?)\s*$', article_text, re.M))
            for key, title in sections.items():
                if title not in headings:
                    raise ValueError(f'Research section {key} does not locate an actual article heading')
            if strict_posters:
                research_prose = substantive_sections(article_text)
    artwork_policy = for_new_build or poster_artwork_required
    checklist = for_new_build or poster_copy_checklist_required
    deep_study = for_new_build or poster_study_depth or poster_lettering_required or artwork_policy or checklist
    if plan.get("reference_selection") or (deep_study and poster_reference_ids(plan)):
        require_reference_study(plan, review_options, deep=deep_study, all_pages=archive is not None,
                                lettering=poster_lettering_required or artwork_policy or checklist, artwork_policy=artwork_policy,
                                checklist=checklist)
    pages = receipt.get('pages')
    if not isinstance(pages, dict) or set(pages) != {s['id'] for s in plan['slides']}:
        raise ValueError('Content review needs a separate decision for each planned page')
    density_protocol = (plan['brief'].get('production') or {}).get('density_protocol')
    selection_protocol = plan['brief'].get('research_selection_protocol')
    if selection_protocol not in (None, RESEARCH_SELECTION_PROTOCOL):
        raise ValueError(f'Unknown research selection protocol: {selection_protocol}')
    seen_checks = {}
    for slide in plan['slides']:
        ident = slide['id']
        row = pages[ident]
        if row.get('issues') != []:
            raise ValueError(f'Close the content or design findings on {ident} before authoring')
        for key in ('audience_test', 'layout_trace', 'observed_result'):
            need_text(row.get(key), f'{ident}.{key}')
        normalized = ' '.join(row['observed_result'].split())
        if normalized in seen_checks:
            raise ValueError(f'{ident} repeats the review for {seen_checks[normalized]}')
        seen_checks[normalized] = ident
        roles = row.get('roles')
        if not isinstance(roles, dict) or not roles or any(not isinstance(v, list) or not v for v in roles.values()):
            raise ValueError(f'{ident} needs named roles for its actual planned text')
        indices = [i for items in roles.values() for i in items]
        if any(type(i) is not int for i in indices) or sorted(indices) != list(range(1, len(slide['content'])+1)):
            raise ValueError(f'{ident} copy roles must cover the exact planned text entries')
        if ident in strict_posters:
            require_poster_layout(slide)
            if artwork_policy:
                require_lettering_routes(plan, slide, receipt['plan_review'])
        if checklist or 'poster_type' in (slide.get('design') or {}):
            require_poster_type(plan, slide, row, checklist=checklist, plan_review=receipt['plan_review'])
        if slide['visuals']:
            need_text(row.get('image_job'), f'{ident}.image_job')
        used_sections = row.get('sections', [])
        if not isinstance(used_sections, list) or any(x not in sections for x in used_sections):
            raise ValueError(f'{ident} needs usable source sections')
        factual_poster = ident in factual_poster_ids
        if factual_poster and (kind == 'creative' or not used_sections):
            raise ValueError(f'{ident} factual poster needs a prepared content draft and section locators')
        if factual_poster and research_prose is not None:
            if any(sections[key] not in research_prose for key in used_sections):
                raise ValueError(f'{ident} needs explanatory prose in each used research section, beyond a source table')
        density = (slide.get('design') or {}).get('density') or {}
        information_page = density_protocol == 'page-density-v1' and density.get('mode') == 'information'
        if kind == 'research' and (slide['sources'] or information_page):
            if not used_sections:
                message = 'needs an article section for its information content' if information_page else 'has factual claims without a trace into the article'
                raise ValueError(f'{ident} {message}')
            if for_new_build and selection_protocol is None:
                raise ValueError('Record the research selection before initializing a new deck (see content-intake.md)')
            if selection_protocol == RESEARCH_SELECTION_PROTOCOL:
                require_research_selection(slide, sections, used_sections)
    if archive is not None and protocol == 'independent-v1':
        previous = prerequisite_rounds(archive, plan)
        outline_round = require_archived_review(archive, plan, 'page-plan')
        if any(item['recorded_at'] > outline_round['recorded_at'] for item in previous.values()):
            raise ValueError('Have the subagent recheck the page plan after the latest research and reference-study approvals')
    return {'status': 'content-and-plan-current', 'pages': len(pages)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('fingerprint', 'check', 'render-poster-study', 'check-poster-study',
                                           'check-reference-study'))
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--output', type=Path, help='Markdown destination for render-poster-study')
    parser.add_argument('--archive', type=Path, help='Project history directory when not beside the plan')
    parser.add_argument('--new-build', action='store_true', help='Apply all new-project checks before authoring a pilot')
    arguments = parser.parse_args()
    active = load(arguments.plan)
    base = arguments.plan.parent
    if arguments.action == 'fingerprint':
        print(fingerprint(active))
    elif arguments.action == 'render-poster-study':
        if not arguments.output or not (used := poster_reference_ids(active)):
            parser.error('render-poster-study needs --output and at least one poster reference')
        selection = active['reference_selection']
        lines = ['# 原海报逐页详解', '']
        for ref_id in sorted(used):
            lines.extend(poster_study_lines(ref_id, selection['pages'][ref_id], selection['poster_studies'][ref_id]))
            lines.append('')
        arguments.output.write_text('\n'.join(lines), encoding='utf-8')
    elif arguments.action in ('check-poster-study', 'check-reference-study'):
        used = reference_ids(active)
        if not used or (arguments.action == 'check-poster-study' and not poster_reference_ids(active)):
            parser.error(f'{arguments.action} needs an actual reference roster')
        require_reviewed_reference(active, base, arguments.archive or base / REVIEW_HISTORY)
        status = 'poster-study-reviewed' if arguments.action == 'check-poster-study' else 'reference-study-reviewed'
        print(json.dumps({'status': status, 'references': sorted(used)}, ensure_ascii=False))
    else:
        print(json.dumps(require(active, base, for_new_build=arguments.new_build, archive=arguments.archive), ensure_ascii=False))
