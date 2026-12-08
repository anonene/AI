"""Check the current approval before writing a deck outline or running production tools."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from content_gate import (accepted_review, reference_ids, require as require_page_plan,
                          require_reviewed_reference)
from grounded_images import review_rows as photo_review_rows
from plan_project import validate as validate_plan
from production_policy import poster_review_applies
from reference_fidelity import enabled as fidelity_enabled, page_rows, pilot_coverage, source_report
from review_archive import DIRECTORY, require_content, require_expansion, sha_bytes
from project_state import read
from workflow_version import current_version


def reference_scope(plan):
    used = reference_ids(plan)
    selection = plan.get('reference_selection') or {}
    if not used and (selection.get('pages') or selection.get('user_references')
                     or plan['brief'].get('design_protocol') == 'reference-detail-v2'):
        raise ValueError('Map the original reference pages to the intended full scope before authoring')
    return used


def outline_inputs(plan, base, archive):
    approvals = {}
    if reference_scope(plan):
        approvals['reference-study'] = require_reviewed_reference(plan, base, archive)['id']
    intake = plan.get('content_intake', {})
    basis = intake.get('basis', {})
    if basis.get('kind') == 'research':
        if intake.get('review_protocol') != 'independent-v1':
            raise ValueError('The research draft needs independent subagent review before writing the outline')
        accepted_review(intake.get('research_review'), 'research', protocol='independent-v1',
                        author=intake.get('author'), base=base)
        if sha_bytes((base / basis['file']).read_bytes()) != basis.get('sha256'):
            raise ValueError('The research draft changed since the independent review')
        approvals['research'] = require_content(archive, plan, 'research')['id']
    return approvals


def pilot_pages(plan):
    ids = {slide['id']: slide for slide in plan['slides']}
    pilots = plan['brief'].get('pilot_pages')
    if pilots is None and len(ids) == 1:
        return set(ids)
    if (not isinstance(pilots, list) or not pilots or any(not isinstance(page, str) or page not in ids for page in pilots)
            or len(set(pilots)) != len(pilots)):
        raise ValueError('The independent full page plan must name its representative pilot page IDs in brief.pilot_pages')
    families = {ids[page].get('page_style', {}).get('family', 'default') for page in pilots}
    if not fidelity_enabled(plan) and len(families) != len(pilots):
        raise ValueError('Use one independently reviewed pilot page per page family before expansion')
    return set(pilots)


def check(plan, base, archive, phase, pages=()):
    if phase == 'outline':
        if pages:
            raise ValueError('The outline preflight checks the original study and research for the full planned scope')
        result = {'status': 'allowed', 'phase': phase, 'approvals': outline_inputs(plan, base, archive)}
        if fidelity_enabled(plan):
            result['workflow_sha256'] = current_version()['sha256']
        return result

    reference_scope(plan)
    validate_plan(plan, photo_policy=True)
    require_page_plan(plan, base, for_new_build=True, archive=archive)
    ids = {slide['id'] for slide in plan['slides']}
    if len(set(pages)) != len(pages) or set(pages) - ids:
        raise ValueError('Production page IDs must be unique and present in the approved full page plan')
    strict_reference = fidelity_enabled(plan)
    coverage = None
    if strict_reference:
        coverage = pilot_coverage(plan, page_rows(plan, source_report(plan, base)), pilot_pages(plan))
    if phase == 'pilot':
        allowed = pilot_pages(plan)
        if len(pages) != 1 or pages[0] not in allowed:
            raise ValueError(f'Pilot production must target one of the approved representative pages: {sorted(allowed)}')
    approvals = {}
    if plan['content_intake'].get('review_protocol') == 'independent-v1':
        approvals['page-plan'] = require_content(archive, plan, 'page-plan')['id']
    if phase == 'full' and len(ids) > 1 and (strict_reference or any(poster_review_applies(plan, slide) for slide in plan['slides'])):
        approvals['expansion'] = require_expansion(archive, plan, base=base)['id']
    requested = list(pages) or [slide['id'] for slide in plan['slides']]
    result = {'status': 'allowed', 'phase': phase, 'pages': requested, 'approvals': approvals}
    if strict_reference:
        result.update(workflow_sha256=current_version()['sha256'], pilot_coverage=coverage)
    inputs = {page: {key.removesuffix(':identity'): {'file': str((base / row['original']).resolve()),
                                                     'subject': row['subject'], 'preserve': row['preserve'],
                                                     'allowed_changes': row['allowed_changes']}
                    for key, row in rows.items() if key.endswith(':identity')}
              for page, rows in photo_review_rows(plan, page_ids=requested).items()}
    if inputs:
        result['photo_inputs'] = inputs
    return result


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'run'))
    parser.add_argument('phase', choices=('outline', 'pilot', 'full'))
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--page', action='append', default=[])
    split = argv.index('--') if '--' in argv else len(argv)
    args = parser.parse_args(argv[:split])
    command = argv[split + 1:]
    if (args.action == 'run') != bool(command):
        parser.error('Provide a command after -- for run; omit it for check')
    base = args.plan.resolve().parent
    try:
        result = check(read(args.plan), base, args.archive or base / DIRECTORY, args.phase, args.page)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f'Authoring blocked: {error}\n')
    print(json.dumps(result, ensure_ascii=False), flush=True)
    if command:
        env = {**os.environ, 'REF_TO_PPTX_PHASE': args.phase,
               'REF_TO_PPTX_APPROVED_PAGES': json.dumps(result.get('pages', []), ensure_ascii=False),
               'REF_TO_PPTX_PHOTO_INPUTS': json.dumps(result.get('photo_inputs', {}), ensure_ascii=False)}
        return subprocess.run(command, check=False, env=env).returncode
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
