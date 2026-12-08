"""Check the font properties explicitly shared by parallel text groups."""
from decimal import Decimal
import json
import re

SVG = '{http://www.w3.org/2000/svg}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
P = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
SVG_AXES = {
    'family': 'font-family',
    'size': 'font-size',
    'weight': 'font-weight',
    'tracking': 'letter-spacing',
    'style': 'font-style',
}
PPT_AXES = {'size': 'sz', 'weight': 'b', 'tracking': 'spc', 'style': 'i'}
DEFAULTS = {'size': '16', 'weight': '400', 'tracking': '0', 'style': 'normal'}


def published_peer_pages(root):
    plan = root / 'project/plan.json'
    if not plan.is_file():
        return {}
    with plan.open(encoding='utf-8-sig') as file:
        return {slide['id']: slide['type_peers'] for slide in json.load(file)['slides']
                if 'type_peers' in slide}


def peer_groups(groups, page_number):
    if groups is None:
        return
    if not isinstance(groups, list):
        raise ValueError(f'Page {page_number}: type_peers needs a list of groups')
    roles = set()
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError(f'Page {page_number}: each type peer group must be an object')
        role, ids, axes = group.get('role'), group.get('ids'), group.get('match')
        if not isinstance(role, str) or not role.strip() or role.strip().casefold() in roles:
            raise ValueError(f'Page {page_number}: each type peer group needs a unique reading role')
        roles.add(role.strip().casefold())
        if not isinstance(ids, list) or len(ids) < 2 or any(not isinstance(x, str) or not x.strip() for x in ids) or len(set(ids)) != len(ids):
            raise ValueError(f'Page {page_number} type peers {role}: list at least two distinct native text IDs')
        if not isinstance(axes, list) or not axes or any(not isinstance(x, str) or x not in SVG_AXES for x in axes) or len(set(axes)) != len(axes):
            raise ValueError(f'Page {page_number} type peers {role}: select distinct match axes from {", ".join(SVG_AXES)}')
        yield role, ids, tuple(axes)


def normalize_svg(axis, value):
    value = (value or '').strip().casefold()
    if axis == 'family':
        return tuple(piece.strip().strip("'\"") for piece in value.split(',') if piece.strip())
    if axis == 'weight':
        value = {'normal': '400', 'bold': '700'}.get(value, value)
    elif axis == 'tracking' and value == 'normal':
        value = '0'
    absolute = re.fullmatch(r'([+-]?(?:\d+(?:\.\d*)?|\.\d+))(px|pt)?', value)
    if absolute:
        number = Decimal(absolute[1])
        return number * 4 / 3 if absolute[2] == 'pt' else number
    return value


def check_equivalent(formats, axes, context):
    if len(set(formats)) == 1:
        return
    differing = [axis for i, axis in enumerate(axes)
                 if len({frozenset(run[i] for run in style) for style in formats}) != 1]
    raise ValueError(f'{context}: peer formatting differs ({", ".join(differing or axes)})')


def verify_svg_peers(svg_root, groups, page_number):
    """Validate declared roles and return the exported shape targets for PPTX readback."""
    groups = list(peer_groups(groups, page_number))
    if not groups:
        return []
    prefix = f'p{page_number}-'
    wanted = {ident for _, ids, _ in groups for ident in ids}
    targets = {}

    def visit(element, inherited, frames):
        if element.tag == SVG + 'defs':
            return
        attrs = {**inherited, **{k: element.attrib[k] for k in SVG_AXES.values() if k in element.attrib}}
        for declaration in element.get('style', '').split(';'):
            prop, sep, value = declaration.partition(':')
            if sep and prop.strip() in SVG_AXES.values():
                attrs[prop.strip()] = value.strip()
        ident = element.get('id', '')
        key = ident if ident in wanted else ident.removeprefix(prefix)
        if key in wanted:
            if key in targets or element.tag != SVG + 'text':
                raise ValueError(f'Page {page_number} type peers: {key} must identify one SVG text element')
            targets[key] = element, []
            frames = targets[key][1]
        if frames is not None and element.text and element.text.strip():
            frames.append(attrs)
        for child in element:
            if child.tag not in (SVG + 'title', SVG + 'desc', SVG + 'metadata'):
                visit(child, attrs, frames)
            if frames is not None and child.tail and child.tail.strip():
                frames.append(attrs)

    visit(svg_root, {}, None)
    export_targets = []
    for role, ids, axes in groups:
        names, formats = [], []
        for ident in ids:
            if ident not in targets or not targets[ident][1]:
                raise ValueError(f'Page {page_number} type peers {role}: {ident} must be existing, nonempty native SVG text')
            element, runs = targets[ident]
            name = element.get('data-pptx-shape-name', '').strip() or element.get('id')
            names.append(name)
            formats.append(frozenset(
                tuple(normalize_svg(axis, attrs.get(SVG_AXES[axis], DEFAULTS.get(axis))) for axis in axes)
                for attrs in runs
            ))
        if len(set(names)) != len(names):
            raise ValueError(f'Page {page_number} type peers {role}: exported shape names must be distinct')
        check_equivalent(formats, axes, f'Page {page_number} SVG type peers {role}')
        export_targets.append((role, axes, tuple(names)))
    return export_targets


def native_signature(parent_props, run_props, axes):
    layers = [element for element in (parent_props, run_props) if element is not None]
    result = []
    for axis in axes:
        if axis == 'family':
            scripts = {}
            for element in layers:
                for script in ('latin', 'ea', 'cs'):
                    font = element.find(A + script)
                    if font is not None:
                        scripts[script] = font.get('typeface', '').strip().casefold()
            result.append(tuple(scripts.get(script, '') for script in ('latin', 'ea', 'cs')))
            continue
        key = PPT_AXES[axis]
        value = next((element.attrib[key] for element in reversed(layers) if key in element.attrib), '')
        if axis in ('weight', 'style'):
            result.append(value.casefold() in ('1', 'true', 'on'))
        else:
            result.append(int(value) if value else 0)
    return tuple(result)


def verify_pptx_peers(slide_root, groups, page_number):
    """Compare documented peer axes on actual native, editable PowerPoint objects."""
    wanted = {name for _, _, names in groups for name in names}
    target = {}
    for shape in slide_root.iter(P + 'sp'):
        props = shape.find(f'{P}nvSpPr/{P}cNvPr')
        name = props.get('name') if props is not None else None
        if name not in wanted:
            continue
        if name in target:
            raise ValueError(f'Page {page_number} PPTX type peers: duplicate shape name {name}')
        target[name] = shape.find(P + 'txBody')
    for role, axes, names in groups:
        formats = []
        for name in names:
            shape_text = target.get(name)
            runs = []
            if shape_text is not None:
                for paragraph in shape_text.findall(A + 'p'):
                    parent_props = paragraph.find(f'{A}pPr/{A}defRPr')
                    for run in paragraph:
                        if run.tag not in (A + 'r', A + 'fld') or not run.findtext(A + 't', default='').strip():
                            continue
                        runs.append(native_signature(parent_props, run.find(A + 'rPr'), axes))
            if not runs:
                raise ValueError(f'Page {page_number} PPTX type peers {role}: missing native text shape {name}')
            formats.append(frozenset(runs))
        check_equivalent(formats, axes, f'Page {page_number} PPTX type peers {role}')
