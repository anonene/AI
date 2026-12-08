"""Keep independent review rounds and the versions that were actually examined."""
import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from grounded_images import PHOTO_CHECK_KEY
from production_policy import POSTER_REVIEW_PROTOCOL, independent_reviewer, poster_review_applies
from poster_checklist import CHECKLIST_KEY
from project_state import digest, read
from reference_fidelity import REF_CHECK_KEY, enabled as fidelity_enabled, page_rows, pilot_coverage, source_report
from workflow_version import current_version, require_version


DIRECTORY = 'review-history'
CONTENT_STAGES = ('research', 'reference-study', 'page-plan')
RECORD_FIELDS = ('stage', 'subject', 'version', 'reviewer', 'verdict', 'report', 'requirements', 'response', 'artifacts')


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def rounds(archive, stage, subject):
    rows = [read_round(path) for path in (archive / stage).glob('*.json')]
    return sorted((row for row in rows if row['subject'] == subject), key=lambda row: row['recorded_at'])


def read_round(path):
    row = read(path)
    if row.get('id') != path.stem or digest({key: row[key] for key in RECORD_FIELDS}) != path.stem:
        raise ValueError(f'Archived review record changed: {path}')
    if ('workflow_sha256' in row['version'] or REF_CHECK_KEY in row['version']) and row.get('order_sha256') != round_order(row):
        raise ValueError(f'Archived review order changed: {path}')
    return row


def round_order(row):
    return digest([row['id'], row['recorded_at'], row['previous']])


def record(archive, stage, subject, version, reviewer, verdict, report, *, requirements=(), response='', artifacts=None,
           track_returns=False):
    if not isinstance(report, (str, dict)) or not report or not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError('Archive the actual independent reviewer and their full report')
    if isinstance(report, str) and not report.strip():
        raise ValueError('The reviewer report is empty')
    if verdict not in ('passed', 'returned', 'pending'):
        raise ValueError('Unknown review verdict')
    if not isinstance(requirements, (list, tuple)) or any(not isinstance(item, str) or not item.strip() for item in requirements):
        raise ValueError('Keep each required correction as a concrete text item')
    if track_returns and verdict == 'returned' and not requirements:
        raise ValueError('A returned round must state what needs to be corrected')
    if not isinstance(response, str):
        raise ValueError('Record the author’s response as text')
    identity = {'stage': stage, 'subject': subject, 'version': version, 'reviewer': reviewer, 'verdict': verdict,
                'report': report, 'requirements': list(requirements), 'response': response, 'artifacts': artifacts or {}}
    key = digest(identity)
    folder = archive / stage
    path = folder / f'{key}.json'
    if path.is_file():
        read_round(path)
        return path
    earlier = rounds(archive, stage, subject)
    previous = earlier[-1] if earlier else None
    if track_returns and previous and previous['verdict'] == 'returned' and not response.strip():
        raise ValueError(f"Record how the previous round's requests were addressed before archiving a new {stage} round")
    row = {**identity, 'id': key, 'recorded_at': datetime.now(timezone.utc).isoformat(),
           'previous': previous['id'] if previous else None}
    row['order_sha256'] = round_order(row)
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with path.open('x', encoding='utf-8') as handle:
            json.dump(row, handle, ensure_ascii=False, indent=2)
    except FileExistsError:
        pass
    return path


def require_latest(archive, stage, subject, version, reviewer, *, report=None):
    history = rounds(archive, stage, subject)
    current = history[-1] if history else None
    if (not current or current['verdict'] != 'passed' or current['version'] != version or current['reviewer'] != reviewer
            or (report is not None and current['report'] != report)):
        raise ValueError(f'Archive the latest passing independent {stage} report for this version ({subject})')
    return current


def content_stage(plan, stage):
    from content_gate import fingerprint
    intake = plan['content_intake']
    if stage == 'reference-study':
        details = intake['reference_study']
        version = {'artifact_sha256': details['sha256'], 'observations': details.get('poster_checks')}
        if 'small_copy_scan' in details:
            version['small_copy_scan'] = details['small_copy_scan']
        return details['review'], version, details['file']
    if stage == 'research':
        basis = intake['basis']
        return intake['research_review'], {'artifact_sha256': basis['sha256'], 'sections': basis['sections']}, basis['file']
    review = intake['plan_review']
    return review, {'artifact_sha256': fingerprint(plan)}, None


def content_version(review, artifact):
    return {**artifact, 'receipt_sha256': review['receipt_sha256'], 'assessment_sha256': digest(review)}


def current_content_version(plan, stage, review, artifact):
    version = content_version(review, artifact)
    if fidelity_enabled(plan):
        version['workflow_sha256'] = current_version()['sha256']
        if stage != 'research':
            version['fidelity_sha256'] = plan['content_intake']['reference_study'].get('fidelity_receipt_sha256')
    return version


def content_subject(plan, stage):
    return digest([slide['id'] for slide in plan['slides']]) if stage == 'page-plan' else 'deck'


def require_content(archive, plan, stage):
    review, artifact, _ = content_stage(plan, stage)
    version = current_content_version(plan, stage, review, artifact)
    current = require_latest(archive, stage, content_subject(plan, stage), version, review['reviewer'])
    if not isinstance(current['report'], str) or sha_bytes(current['report'].encode('utf-8')) != review['receipt_sha256']:
        raise ValueError(f'The archived {stage} report differs from the independent review receipt')
    if stage == 'reference-study' and fidelity_enabled(plan):
        raw = current['artifacts'].get('fidelity_report')
        if not isinstance(raw, str) or sha_bytes(raw.encode('utf-8')) != version['fidelity_sha256']:
            raise ValueError('Archive the unchanged independent reference-fidelity report with the original study')
    if stage == 'page-plan' and fidelity_enabled(plan):
        from content_gate import check_fidelity_plan_review
        check_fidelity_plan_review(plan, current['report'])
    return current


def prerequisite_rounds(archive, plan):
    stages = []
    if plan['content_intake']['basis']['kind'] == 'research':
        stages.append('research')
    if plan.get('reference_selection'):
        stages.append('reference-study')
    return {stage: require_content(archive, plan, stage) for stage in stages}


def copy_content_history(source, destination):
    for stage in CONTENT_STAGES + ('expansion',):
        for path in (source / stage).glob('*.json'):
            target = destination / stage / path.name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as handle:
                handle.write(path.read_bytes())


def copy_pilot_history(decision, destination):
    for family, proof in decision['artifacts']['pilots'].items():
        source = Path(proof['path']) / DIRECTORY
        shutil.copytree(source, destination / 'pilots' / digest(family)[:16])


def archive_content(plan_path, archive, stage, response):
    from content_gate import check_fidelity_plan_review, independent_review
    plan = read(plan_path)
    intake = plan['content_intake']
    if intake.get('review_protocol') != 'independent-v1':
        raise ValueError('Archive the report from an independent-v1 review')
    review, artifact, artifact_file = content_stage(plan, stage)
    independent_review(review, stage, intake.get('author'), plan_path.parent, allow_returned=True)
    requirements = review['issues']
    passed = (requirements == [] and review['score'] >= review['minimum']
              and all(item['score'] >= 4 for item in review['items'] if item.get('critical')))
    if passed and stage == 'page-plan':
        prerequisite_rounds(archive, plan)
    report = (plan_path.parent / review['receipt']).read_bytes()
    if sha_bytes(report) != review['receipt_sha256']:
        raise ValueError('The review report changed before archiving')
    if stage == 'page-plan' and fidelity_enabled(plan):
        check_fidelity_plan_review(plan, report.decode('utf-8'))
    if artifact_file:
        body = (plan_path.parent / artifact_file).read_bytes()
        if sha_bytes(body) != artifact['artifact_sha256']:
            raise ValueError('The reviewed source changed before archiving')
        snapshot = {Path(artifact_file).name: body.decode('utf-8')}
    else:
        snapshot = {'plan.json': {key: value for key, value in plan.items() if key != 'content_intake'}}
    if stage == 'reference-study' and fidelity_enabled(plan):
        source_report(plan, plan_path.parent)
        proof = (plan_path.parent / intake['reference_study']['fidelity_receipt']).read_bytes()
        snapshot['fidelity_report'] = proof.decode('utf-8')
    return record(archive, stage, content_subject(plan, stage), current_content_version(plan, stage, review, artifact), review['reviewer'],
                  'passed' if passed else 'returned', report.decode('utf-8'), requirements=requirements,
                  response=response, artifacts={'review': review, **snapshot}, track_returns=True)


def expansion_version(plan):
    from content_gate import fingerprint
    return {'full_plan_sha256': fingerprint(plan)}


def content_approval_ids(archive, plan):
    current = prerequisite_rounds(archive, plan)
    current['page-plan'] = require_content(archive, plan, 'page-plan')
    return {stage: row['id'] for stage, row in current.items()}


def require_expansion(archive, plan, *, base=None):
    version = expansion_version(plan)
    history = rounds(archive, 'expansion', 'deck')
    current = history[-1] if history else None
    if (not current or current['verdict'] != 'passed' or current['version'].get('full_plan_sha256') != version['full_plan_sha256']
            or not independent_reviewer(current['reviewer'], plan['content_intake'].get('author'))):
        raise ValueError('Complete one reviewed pilot and archive the independent expansion decision before building the full poster deck')
    if current['version']['content_approvals'] != content_approval_ids(archive, plan):
        raise ValueError('A prerequisite review changed since the expansion approval; obtain a new decision')
    pilots = current['artifacts']['pilots']
    if fidelity_enabled(plan):
        from authoring_gate import pilot_pages
        selected = pilot_pages(plan)
        rows = page_rows(plan, source_report(plan, base or archive.parent))
        expected_coverage = pilot_coverage(plan, rows, selected)
        require_version(current['version'].get('workflow_sha256'), label='expansion approval')
        if (set(pilots) != selected or {key: proof.get('page') for key, proof in pilots.items()} != {key: key for key in selected}
                or current['version'].get('pilot_coverage') != expected_coverage
                or current['version'].get('pilot_evidence_sha256') != digest(pilots)
                or current['version'].get('reviewer_report_sha256') != sha_bytes(current['report'].encode('utf-8'))):
            raise ValueError('Expansion needs the approved pilot for every frozen reference challenge')
        check_expansion_report(current['report'], plan, current['reviewer'], selected,
                               evidence_sha256=expansion_evidence_sha(current['version']))
    from review_gate import verified_export
    for proof in pilots.values():
        pilot = Path(proof['path'])
        verified, exported = verified_export(pilot)
        if (verified['build_digest'] != proof['build_digest'] or exported['pptx_sha256'] != proof['pptx_sha256']
                or read(pilot / 'visual-review.json') != proof['visual_review']):
            raise ValueError('A pilot changed since the independent expansion approval; obtain a new decision')
        if proof.get('pilot_score'):
            scores = rounds(pilot / DIRECTORY, 'pilot-score', 'pilot')
            if not scores or scores[-1]['id'] != proof['pilot_score']:
                raise ValueError('The pilot scoring decision changed after expansion was approved')
    return current


def expansion_pilots(pilots, plan, *, verified):
    from review_gate import verified_export
    strict_reference = fidelity_enabled(plan)
    planned = {slide['id']: slide for slide in plan['slides'] if strict_reference or poster_review_applies(plan, slide)}
    protocol = plan['brief'].get('design_protocol')
    evidence = {}
    for pilot in pilots:
        build = read(pilot / 'build.json')
        if len(build['pages']) != 1 or build['pages'][0]['id'] not in planned:
            raise ValueError('Expansion review needs a one-page pilot from the planned deck')
        page_id = build['pages'][0]['id']
        family = page_id if strict_reference else planned[page_id].get('page_style', {}).get('family', 'default')
        if family in evidence:
            raise ValueError(f'Submit the representative pilot for family {family} once')
        proof = {'page': page_id, 'build_digest': build.get('build_digest'), 'path': str(pilot.resolve())}
        if verified:
            pilot_plan = read(pilot / 'project/plan.json')
            pilot_slide = pilot_plan['slides'][0]
            if ((not strict_reference and (build.get('poster_review_protocol') != POSTER_REVIEW_PROTOCOL
                    or not build.get('poster_copy_checklist_required') or not poster_review_applies(pilot_plan, pilot_slide)))
                    or not build.get('review_archive_required')
                    or pilot_plan['content_intake']['author'] != plan['content_intake']['author']
                    or pilot_plan['brief'].get('design_protocol') != protocol
                    or any(pilot_slide.get(key) != planned[page_id].get(key)
                           for key in ('id', 'reference_use', 'content', 'design', 'page_style'))):
                raise ValueError(f'Pilot {page_id} must have current review and match its approved full-deck design')
            if strict_reference:
                require_version(build.get('workflow_sha256'), label=f'pilot {page_id}')
                expected = plan['content_intake']['reference_study']['fidelity_receipt_sha256']
                if build.get('reference_fidelity_sha256') != expected:
                    raise ValueError(f'Pilot {page_id} needs the current frozen reference relations')
            verified_build, exported = verified_export(pilot)
            proof.update(build_digest=verified_build['build_digest'], pptx_sha256=exported['pptx_sha256'])
            proof['visual_review'] = read(pilot / 'visual-review.json')
            if protocol == 'reference-detail-v2' and not strict_reference:
                scores = rounds(pilot / DIRECTORY, 'pilot-score', 'pilot')
                pilot_score_report = json.loads(scores[-1]['report'].lstrip('\ufeff')) if scores else {}
                if (not scores or scores[-1]['verdict'] != 'passed'
                        or pilot_score_report.get('evidence', {}).get('pptx', {}).get('sha256', '').lower() != exported['pptx_sha256']):
                    raise ValueError(f'Archive an independent fidelity score for the current PPTX of pilot {page_id}')
                proof['pilot_score'] = scores[-1]['id']
        evidence[family] = proof
    return planned, evidence


def expansion_state(plan, archive, base, planned, evidence):
    from content_gate import require
    strict_reference = fidelity_enabled(plan)
    expected_families = {slide.get('page_style', {}).get('family', 'default') for slide in planned.values()}
    if not strict_reference and (missing := expected_families - evidence.keys()):
        raise ValueError('Expansion still needs independent poster pilots for: ' + ', '.join(sorted(missing)))
    require(plan, base if strict_reference else None, for_new_build=strict_reference, archive=archive,
            poster_study_depth=True, poster_lettering_required=True, poster_artwork_required=True,
            poster_copy_checklist_required=True, photo_policy=True)
    accepted_pages = {proof['page'] for proof in evidence.values()}
    if strict_reference or plan['brief'].get('pilot_pages'):
        from authoring_gate import pilot_pages
        if accepted_pages != pilot_pages(plan).intersection(planned):
            raise ValueError('Expansion evidence must use the representative pages in the approved full plan')
    version = {**expansion_version(plan), 'pilot_evidence_sha256': digest(evidence)}
    if strict_reference:
        rows = page_rows(plan, source_report(plan, base))
        version.update(workflow_sha256=current_version()['sha256'], pilot_coverage=pilot_coverage(plan, rows, accepted_pages))
    version['content_approvals'] = content_approval_ids(archive, plan)
    return version


def expansion_evidence_sha(version):
    return digest({key: value for key, value in version.items() if key != 'reviewer_report_sha256'})


def expansion_form(pilots, plan, archive, base):
    planned, evidence = expansion_pilots(pilots, plan, verified=True)
    version = expansion_state(plan, archive, base, planned, evidence)
    return {'evidence_sha256': expansion_evidence_sha(version), 'version': version,
            'pilots': {key: {field: value for field, value in row.items() if field != 'visual_review'} for key, row in evidence.items()}}


def archive_expansion(pilots, plan, archive, reviewer, verdict, report_path, requirements, response, *, base=None,
                      reviewer_sha256=None):
    if not independent_reviewer(reviewer, plan['content_intake'].get('author')):
        raise ValueError('Ask a subagent other than the deck author to check the order and authorize expansion')
    raw_report = report_path.read_bytes()
    report = raw_report.decode('utf-8')
    strict_reference = fidelity_enabled(plan)
    if strict_reference and sha_bytes(raw_report) != reviewer_sha256:
        raise ValueError('The expansion report must match the SHA256 supplied by the independent reviewer')
    planned, evidence = expansion_pilots(pilots, plan, verified=verdict == 'passed')
    version = {**expansion_version(plan), 'pilot_evidence_sha256': digest(evidence)}
    if strict_reference:
        version['workflow_sha256'] = current_version()['sha256']
    if verdict == 'passed':
        version = expansion_state(plan, archive, base or archive.parent, planned, evidence)
        accepted_pages = {proof['page'] for proof in evidence.values()}
        receipt_evidence = None
        if strict_reference:
            receipt_evidence = expansion_evidence_sha(version)
            version['reviewer_report_sha256'] = reviewer_sha256
        check_expansion_report(report, plan, reviewer, accepted_pages, evidence_sha256=receipt_evidence)
    return record(archive, 'expansion', 'deck', version, reviewer, verdict,
                  report, requirements=requirements, response=response,
                  artifacts={'pilots': evidence}, track_returns=True)


def check_expansion_report(report, plan, reviewer, pilot_ids, *, evidence_sha256=None):
    try:
        report = json.loads(report.lstrip('\ufeff'))
    except json.JSONDecodeError as error:
        raise ValueError('Expansion approval needs the independent reviewer’s structured report') from error
    if not isinstance(report, dict) or report.get('reviewer') != reviewer or report.get('verdict') != 'passed':
        raise ValueError('The independent expansion report must name its reviewer and give an explicit passing verdict')
    if evidence_sha256 is not None and report.get('evidence_sha256') != evidence_sha256:
        raise ValueError('The independent expansion report needs the evidence_sha256 for the current plan and pilot exports')
    required = {'page-plan', 'html', 'ppt'}
    if plan['content_intake']['basis']['kind'] == 'research':
        required.add('research')
    if plan.get('reference_selection'):
        required.add('reference-study')
    checks = report.get('sequence')
    if not concrete_notes(checks, required):
        raise ValueError('Expansion reviewer must give a concrete sequence observation for every applicable step')
    poster_ids = {slide['id'] for slide in plan['slides'] if poster_review_applies(plan, slide)} & pilot_ids
    small_type = report.get('small_type', {})
    if not isinstance(small_type, dict) or small_type.keys() != poster_ids:
        raise ValueError('Expansion reviewer must check small copy for each pilot page ID')
    for ident, observations in small_type.items():
        if not concrete_notes(observations, {'reference', 'html', 'ppt'}):
            raise ValueError(f'Expansion reviewer must locate and describe the small copy in the reference, HTML and PPTX for {ident}')


def concrete_notes(notes, required):
    return isinstance(notes, dict) and required <= notes.keys() and all(
        isinstance(notes[key], str) and sum(c.isalnum() for c in notes[key]) >= 12 for key in required)


def archive_visual(root, stage, page, evidence, original, observation, *, reviewer_file=None):
    archive = root / DIRECTORY
    folder = 'screenshots' if stage == 'html' else 'ppt-render'
    path = root / folder / f'{int(page):02}.png'
    artifacts = {'observation': observation}
    if reviewer_file:
        artifacts['reviewer_file_sha256'] = reviewer_file
    if path.is_file():
        data = path.read_bytes()
        screenshot_hash = sha_bytes(data)
        if screenshot_hash != evidence['screenshot_sha256']:
            raise ValueError('The reviewed screenshot changed before archiving')
        snapshot = archive / 'screenshots' / f'{screenshot_hash}.png'
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        try:
            with snapshot.open('xb') as handle:
                handle.write(data)
        except FileExistsError:
            pass
        artifacts['screenshot'] = snapshot.relative_to(archive).as_posix()
    notes = [*observation.get('poster', {}).values()]
    notes.extend(observation.get(CHECKLIST_KEY, {}).values())
    notes.extend(observation.get(PHOTO_CHECK_KEY, {}).values())
    notes.extend(observation.get(REF_CHECK_KEY, {}).values())
    if 'density' in observation:
        notes.append(observation['density'])
    requirements = [note['observation'] for note in notes if note['status'] == 'failed']
    verdict = 'returned' if requirements else 'pending' if any(note['status'] == 'pending' for note in notes) else 'passed'
    return record(archive, stage, page, evidence, observation['reviewer'], verdict, original,
                  requirements=requirements, response=original.get('response', ''), artifacts=artifacts, track_returns=True)


def markdown_history(archive):
    names = {'research': '调研', 'reference-study': '原图拆解', 'page-plan': '逐页设计', 'html': 'HTML 实渲',
             'ppt': 'PPTX 实渲', 'pilot-score': '试排评分', 'expansion': '扩稿放行'}
    verdicts = {'passed': '通过', 'returned': '退回', 'pending': '待核对'}
    records = {}
    for folder in (archive, *(archive / 'pilots').glob('*')):
        for stage in names:
            for path in (folder / stage).glob('*.json'):
                if path.stem not in records:
                    records[path.stem] = (read_round(path), path, folder)
    lines = ['# 独立评审逐轮记录', '']
    for index, (row, path, folder) in enumerate(sorted(records.values(), key=lambda entry: entry[0]['recorded_at']), 1):
        subject = f'（第 {row["subject"]} 页）' if row['stage'] in ('html', 'ppt') else ''
        lines.extend([f'## {index}. {names[row["stage"]]}{subject} · {verdicts[row["verdict"]]}', '',
                      f'{row["recorded_at"]}　评审 {row["reviewer"]}　记录 `{path.relative_to(archive).as_posix()}`', ''])
        if row['previous']:
            lines.extend([f'上一轮 `{row["previous"]}`', ''])
        if row['requirements']:
            lines.extend(['**退回要求**', '', *[f'- {note}' for note in row['requirements']], ''])
        if row['response']:
            lines.extend(['**本轮修改说明**', '', row['response'], ''])
        if screenshot := row['artifacts'].get('screenshot'):
            lines.extend([f'本轮截图 `{(folder / screenshot).relative_to(archive).as_posix()}`', ''])
        report = row['report']
        if isinstance(report, dict):
            report = '\n'.join(['```json', json.dumps(report, ensure_ascii=False, indent=2), '```'])
        elif row['stage'] in ('pilot-score', 'expansion') and report.lstrip('\ufeff \r\n').startswith('{'):
            report = '\n'.join(['```json', report, '```'])
        lines.extend(['**评审原报告**', '', report, ''])
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    content = actions.add_parser('content')
    content.add_argument('--stage', choices=CONTENT_STAGES, required=True)
    expansion = actions.add_parser('expansion')
    expansion.add_argument('--pilot', required=True, type=Path, action='append')
    expansion.add_argument('--reviewer', required=True)
    expansion.add_argument('--verdict', choices=('passed', 'returned'), required=True)
    expansion.add_argument('--report', required=True, type=Path)
    expansion.add_argument('--reviewer-sha256')
    expansion.add_argument('--requirement', action='append', default=[])
    form = actions.add_parser('expansion-form')
    form.add_argument('--pilot', required=True, type=Path, action='append')
    form.add_argument('--plan', required=True, type=Path)
    form.add_argument('--archive', type=Path)
    form.add_argument('--output', type=Path)
    check = actions.add_parser('check-expansion')
    check.add_argument('--plan', required=True, type=Path)
    check.add_argument('--archive', type=Path)
    history = actions.add_parser('show')
    history.add_argument('--archive', required=True, type=Path)
    history.add_argument('--output', type=Path)
    for action in (content, expansion):
        action.add_argument('--plan', required=True, type=Path)
        action.add_argument('--archive', type=Path)
        action.add_argument('--response', type=Path, help='Markdown response to the prior round’s requirements')
    args = parser.parse_args()
    if args.action == 'show':
        result = markdown_history(args.archive)
        if args.output:
            args.output.write_text(result, encoding='utf-8')
        else:
            print(result)
        return
    archive = args.archive or args.plan.parent / DIRECTORY
    if args.action == 'expansion-form':
        result = json.dumps(expansion_form(args.pilot, read(args.plan), archive, args.plan.parent), ensure_ascii=False, indent=2)
        if args.output:
            args.output.write_text(result, encoding='utf-8')
        else:
            print(result)
        return
    if args.action == 'check-expansion':
        print(require_expansion(archive, read(args.plan), base=args.plan.parent)['id'])
        return
    response = args.response.read_text(encoding='utf-8-sig') if args.response else ''
    if args.action == 'content':
        path = archive_content(args.plan, archive, args.stage, response)
    else:
        plan = read(args.plan)
        path = archive_expansion(args.pilot, plan, archive, args.reviewer, args.verdict, args.report, args.requirement, response,
                                 base=args.plan.parent, reviewer_sha256=args.reviewer_sha256)
    print(path)


if __name__ == '__main__':
    main()
