"""Bind the authored type choices to role-specific specimens and actual SVG objects."""
from hashlib import sha256
from io import BytesIO
import re
from urllib.parse import urlsplit

from visual_system import mapping, require_text


TRIAL = 'data-ref-font-trial'
XLINK = '{http://www.w3.org/1999/xlink}href'
MODES = {'compared', 'specified', 'limited', 'lettering'}


def validate_trials(plan, base=None, *, required=False):
    records = plan.get('font_trials')
    if records is None and not required:
        return None
    trials = mapping(records, 'font_trials (actual-text font specimens by role)')
    for role, trial in trials.items():
        field = f'font_trials.{role}'
        trial = mapping(trial, field)
        mode = trial.get('mode')
        if not isinstance(mode, str) or mode not in MODES:
            raise ValueError(f'{field} needs mode compared, specified, limited or lettering')
        for key in ('sample', 'effect', 'decision'):
            require_text(trial.get(key), f'{field}.{key}')
        if mode != 'lettering':
            require_text(trial.get('family'), f'{field}.family')
        if mode == 'specified':
            require_text(trial.get('basis'), f'{field}.basis (user, brand or preserved template)')
            continue
        if mode == 'limited':
            require_text(trial.get('basis'), f'{field}.basis (source or editability constraint)')
            require_text(trial.get('search'), f'{field}.search (attempt and result)')
        direct_artwork = mode == 'lettering' and 'artwork_basis' in trial
        if direct_artwork:
            require_text(trial['artwork_basis'], f'{field}.artwork_basis (the glyph or text-image relation requiring artwork)')
        require_text(trial.get('board'), f'{field}.board')
        fingerprint = trial.get('board_sha256', '')
        if not isinstance(fingerprint, str) or not re.fullmatch(r'[0-9a-f]{64}', fingerprint):
            raise ValueError(f'{field}.board_sha256 must identify the reviewed specimen')
        if base is not None:
            board = (base / trial['board']).resolve()
            if not board.is_relative_to(base.resolve()) or board.suffix.lower() not in ('.png', '.jpg', '.jpeg') or not board.is_file():
                raise ValueError(f'{field}.board must be a saved local specimen beside the plan')
            if sha256(board.read_bytes()).hexdigest() != fingerprint:
                raise ValueError(f'{field}.board changed after the font trial')
        candidates = trial.get('candidates', [] if direct_artwork else None)
        minimum = 2 if mode == 'compared' else 0 if direct_artwork else 1
        if not isinstance(candidates, list) or len(candidates) < minimum:
            raise ValueError(f'{field} needs actual candidate results')
        sources = set()
        families = set()
        for candidate in candidates:
            candidate = mapping(candidate, field + '.candidate')
            for key in ('family', 'source', 'observation'):
                require_text(candidate.get(key), f'{field}.candidate.{key}')
            family = candidate['family'].strip().casefold()
            if family in families:
                raise ValueError(f'{field} repeats a candidate family')
            families.add(family)
            link = urlsplit(candidate['source'])
            if link.scheme in ('https', 'http') and link.hostname:
                sources.add(family)
        if mode == 'compared' and not sources:
            raise ValueError(f'{field} needs a candidate researched from a public font source')
        if mode == 'lettering' and not direct_artwork and not sources:
            require_text(trial.get('search'), f'{field}.search (attempt and result)')
        if mode != 'lettering' and trial['family'].strip().casefold() not in families:
            raise ValueError(f'{field}.family must name the tested winner')
    return trials


def check_svg(root, source_dir, trials, slide, page_review, *, staged=None, slide_plan=None, prefix=''):
    layout = ((slide_plan or {}).get('design') or {}).get('poster_layout') or {}
    text_groups = layout.get('text', [])
    artwork_groups = [group for group in text_groups if group.get('artwork_trial')]
    exceptions = {ref for ref, row in layout.get('artwork_exceptions', {}).items() if row['mode'] == 'editable-text'}
    editable_groups = [group for group in text_groups if exceptions.intersection(group.get('artwork_sources', []))]
    if trials is None:
        if artwork_groups or editable_groups:
            raise ValueError(f'{slide} needs the reviewed lettering trial for each planned artwork or editable display group')
        return
    used = {}
    nodes = {}
    visible_text = set()
    artwork = {}

    def visit(element, role=None, family=None):
        tag = element.tag.rsplit('}', 1)[-1]
        if tag == 'defs':
            return
        if ident := element.get('id'):
            nodes[ident] = element
        role = element.get(TRIAL, role)
        inline = re.search(r'(?:^|;)\s*font-family\s*:\s*([^;]+)', element.get('style', ''))
        family = inline[1] if inline else element.get('font-family', family)
        text = ' '.join(''.join(element.itertext()).split()) if tag in ('text', 'tspan') else ''
        if text:
            visible_text.add(element)
            trial = trials.get(role, {})
            actual = (family or '').split(',')[0].strip().strip("'\"").casefold()
            if trial.get('mode') == 'lettering' or not actual or actual != trial.get('family', '').strip().casefold():
                raise ValueError(f'{slide} text {element.get("id") or tag} must use the tested family via {TRIAL}')
            used.setdefault(role, set()).add(text)
        if tag == 'image' and element.get(TRIAL) is not None:
            trial = trials.get(role, {})
            if trial.get('mode') != 'lettering' or element.get('aria-label') != trial['sample']:
                raise ValueError(f'{slide} lettering image needs its artwork trial and exact aria-label')
            used.setdefault(role, set()).add(' '.join(trial['sample'].split()))
            artwork[element] = role
            href = element.get('href') or element.get(XLINK, '')
            path = (source_dir / href).resolve()
            data = (staged or {}).get(path)
            if path.suffix.lower() != '.png' or (data is None and not path.is_file()):
                raise ValueError(f'{slide} lettering needs a local transparent PNG')
            from PIL import Image
            with Image.open(BytesIO(data) if data is not None else path) as image:
                alpha = image.convert('RGBA').getchannel('A').getextrema()
                if image.format != 'PNG' or alpha[0] == 255 or alpha[1] == 0:
                    raise ValueError(f'{slide} lettering PNG needs both visible ink and transparency')
        for child in element:
            visit(child, role, family)

    visit(root)
    for group in artwork_groups:
        ident = group['id']
        role = group['artwork_trial']
        holder = nodes.get(prefix + ident)
        descendants = set(holder.iter()) if holder is not None else set()
        images = descendants.intersection(artwork)
        if len(images) != 1 or any(artwork[node] != role for node in images) or descendants & visible_text:
            raise ValueError(f'{slide} text group {ident} must use its approved independent lettering PNG via {TRIAL}')
        expected = ''.join(slide_plan['content'][index - 1] for index in group['copy'])
        if ''.join(trials[role]['sample'].split()) != ''.join(expected.split()):
            raise ValueError(f'{slide} lettering PNG for {ident} must contain the exact planned words')
    for group in editable_groups:
        holder = nodes.get(prefix + group['id'])
        descendants = set(holder.iter()) if holder is not None else set()
        if not descendants & visible_text or descendants.intersection(artwork):
            raise ValueError(f"{slide} text group {group['id']} must use editable text as explicitly requested")
    reviews = mapping(page_review, f'{slide}.font_review')
    if set(reviews) != set(used):
        raise ValueError(f'{slide} needs a fresh font review for each type role actually used on this page')
    for role, actual_texts in used.items():
        field = f'{slide}.font_review.{role}'
        review = mapping(reviews[role], field)
        if review.get('decision') not in ('choose', 'retain'):
            raise ValueError(f'{field}.decision must be choose or retain')
        require_text(review.get('observation'), f'{field}.observation')
        require_text(review.get('sample'), f'{field}.sample')
        sample = ' '.join(review['sample'].split())
        if not any(sample in text for text in actual_texts):
            raise ValueError(f'{field}.sample must be actual text using this role on this page')
