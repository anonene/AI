"""Validate the provenance of AI images and prepare real-photo edit review rows."""

from hashlib import sha256
import re


PHOTO_CHECK_KEY = 'photo_edit_checks'
PHOTO_AUTHOR_KEY = 'photo_edit_author'


def source_ancestry(source_id, sources, seen=()):
    if source_id not in sources or source_id in seen:
        raise ValueError('Unknown or cyclic source: ' + source_id)
    source = sources[source_id]
    ids = {source_id}
    if source['kind'] == 'derived':
        parents = source.get('parents')
        if not isinstance(parents, list) or not parents:
            raise ValueError('Derived source needs parents: ' + source_id)
        for parent in parents:
            ids.update(source_ancestry(parent, sources, (*seen, source_id)))
    return ids


def source_kinds(source_id, sources):
    lineage = [sources[ident] for ident in source_ancestry(source_id, sources)]
    result = {source['kind'] for source in lineage if source['kind'] != 'derived'}
    if any(source.get('method') == 'ai-edit' for source in lineage):
        result.add('generated')
    return result


def positive_text(value):
    return isinstance(value, str) and bool(value.strip())


def photo_edit_record(edit_source, sources):
    field = f"AI edit {edit_source['id']}"
    edit = edit_source.get('ai_edit')
    if (edit_source['kind'] != 'derived' or not isinstance(edit, dict)
            or not positive_text(edit.get('base')) or edit['base'] not in edit_source.get('parents', [])):
        raise ValueError(f'{field} needs a specific original photo as its declared direct base')
    photo_source = sources[edit['base']]
    photo = photo_source.get('photo_base')
    if photo_source['kind'] not in ('supplied', 'external') or not isinstance(photo, dict):
        raise ValueError(f'{field} needs an original supplied or external photograph, including a usable template photo')
    if (not positive_text(photo.get('subject')) or not positive_text(photo.get('file'))
            or not re.fullmatch(r'[0-9a-f]{64}', str(photo.get('sha256', '')))):
        raise ValueError(f'{field} needs the named real subject, local original photo and its SHA-256')
    if any(not positive_text(edit.get(key)) for key in ('tool', 'changes')):
        raise ValueError(f'{field} needs the actual edit tool and allowed modifications')
    preserve = edit.get('preserve')
    if not isinstance(preserve, list) or not preserve or not all(map(positive_text, preserve)):
        raise ValueError(f'{field} needs specific identifying features that must stay intact')
    return photo_source, photo, edit


def review_rows(plan, *, strict=False, base=None, page_ids=None):
    """Check new raster provenance and collect editable-photo comparisons by slide."""
    sources = {source['id']: source for source in plan.get('sources', [])}
    assets = {asset['id']: asset for asset in plan.get('assets', [])}
    rows = {}
    checked = set()
    for slide in plan['slides']:
        if page_ids is not None and slide['id'] not in page_ids:
            continue
        for visual in slide['visuals']:
            if visual['kind'] != 'raster':
                continue
            asset = assets[visual['asset']]
            lineage = [sources[ident] for ident in sorted(source_ancestry(asset['source'], sources))]
            for source in lineage:
                if ((strict and source['kind'] == 'derived' and source.get('method') not in ('ordinary', 'ai-edit'))
                        or ('ai_edit' in source and source.get('method') != 'ai-edit')):
                    raise ValueError(f"Derived image source {source['id']} must declare ordinary or ai-edit method accurately")
            created = any(source['kind'] == 'generated' for source in lineage)
            edits = [source for source in lineage if source.get('method') == 'ai-edit']
            if not created and not edits:
                continue
            subject = asset.get('image_subject')
            if (strict or edits or subject is not None) and subject not in ('real', 'creative'):
                raise ValueError(f"Generated image {asset['id']} must classify its subject as real or creative")
            if subject == 'real' and (created or not edits):
                raise ValueError(f"Real subject {asset['id']} requires AI editing of an original photograph, with no from-scratch generated depiction")
            if edits and subject != 'real':
                raise ValueError(f"AI photo edit {asset['id']} must preserve and declare the real subject")
            for source in edits:
                photo_source, photo, edit = photo_edit_record(source, sources)
                original = (base / photo['file']).resolve() if base is not None else photo['file']
                if base is not None and photo_source['id'] not in checked:
                    try:
                        actual = sha256(original.read_bytes()).hexdigest()
                    except OSError as error:
                        raise ValueError(f"Original photo for {source['id']} is unavailable: {photo['file']}") from error
                    if actual != photo['sha256']:
                        raise ValueError(f"Original photo for {source['id']} changed after its base was selected")
                    checked.add(photo_source['id'])
                slug = f"{asset['id']}:{source['id']}"
                page = rows.setdefault(slide['id'], {})
                proof = {'asset': asset['id'], 'subject': photo['subject'], 'original': str(original),
                         'source': photo_source['locator'], 'original_sha256': photo['sha256'],
                         'preserve': edit['preserve'], 'allowed_changes': edit['changes'],
                         'placements': [*page.get(f'{slug}:identity', {}).get('placements', []), visual['placement']]}
                page[f'{slug}:identity'] = {**proof, 'check': '与实拍同位对照，核对保留项、主体轮廓、地貌或结构及相对位置。'}
                page[f'{slug}:treatment'] = {**proof, 'check': '核对变化限于获准范围，检查错误新增细节、假纹理、边缘与不自然的光影。'}
    return rows
