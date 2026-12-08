"""Shortlist explicitly selected PPTX templates and inspect their native slots."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from inspect_reference import NS, part_relationships, related_part, relationship_target
from verify_pptx import R, ordered_slides


CHART_TAGS = {
    '{http://schemas.openxmlformats.org/drawingml/2006/chart}chart',
    '{http://schemas.microsoft.com/office/drawing/2014/chartex}chart',
}
TITLE_TYPES = {'title', 'ctrTitle'}
EMU_PER_POINT = 12700


def points(value):
    return round(int(value) / EMU_PER_POINT, 2)


def xml_bool(value):
    return value in ('1', 'true')


def shape_tree(container, groups=(), inherited_hidden=False):
    for node in container:
        identity = node.find('*/p:cNvPr', NS)
        if identity is None:
            continue
        hidden = inherited_hidden or xml_bool(identity.get('hidden'))
        if node.tag == f"{{{NS['p']}}}grpSp":
            yield from shape_tree(node, (*groups, identity.get('id')), hidden)
        else:
            yield node, identity, groups, hidden


def placeholder(shape):
    return shape.find('*/p:nvPr/p:ph', NS)


def transform_for(shape):
    transform = shape.find('p:spPr/a:xfrm', NS)
    if transform is None:
        transform = shape.find('p:xfrm', NS)
    return transform


def layout_placeholders(archive, slide_part, members):
    layout = related_part(archive, slide_part, 'slideLayout', members)
    if layout is None:
        return []
    return ET.fromstring(archive.read(layout)).findall('.//p:sp', NS)


def slot_bounds(shape, ph, layout_shapes):
    transform = transform_for(shape)
    origin = 'slide'
    extent = transform.find('a:ext', NS) if transform is not None else None
    if extent is None and ph is not None:
        index = ph.get('idx', '0')
        matching = [
            candidate for candidate in layout_shapes
            if (layout_ph := placeholder(candidate)) is not None and layout_ph.get('idx', '0') == index
        ]
        if len(matching) == 1:
            transform = transform_for(matching[0])
            origin = 'layout'
    if transform is None:
        return None
    offset, extent = transform.find('a:off', NS), transform.find('a:ext', NS)
    if extent is None:
        return None
    result = {
        'source': origin,
        'width': points(extent.attrib['cx']),
        'height': points(extent.attrib['cy']),
    }
    if offset is not None:
        result.update(x=points(offset.attrib['x']), y=points(offset.attrib['y']))
    if transform.get('rot'):
        result['rotation_deg'] = int(transform.get('rot')) / 60000
    return result


def authored_text(body):
    paragraphs = []
    for para in body.findall('a:p', NS):
        items = []
        for child in para:
            if child.tag == f"{{{NS['a']}}}br":
                items.append('\n')
            else:
                items.append(child.findtext('a:t', '', NS))
        paragraphs.append(''.join(items))
    return '\n'.join(paragraphs)


def slide_objects(root):
    container = root.find('p:cSld/p:spTree', NS)
    if container is None:
        raise ValueError('The slide has no shape tree.')
    for node, identity, groups, hidden in shape_tree(container):
        data = node.find('a:graphic/a:graphicData', NS)
        chart = next((child for child in data if child.tag in CHART_TAGS), None) if data is not None else None
        table = data.find('a:tbl', NS) if data is not None else None
        body = node.find('p:txBody', NS)
        if chart is not None:
            kind, payload = 'native_chart', chart
        elif table is not None:
            kind, payload = 'native_table', table
        elif body is not None:
            kind, payload = 'text', body
        elif node.tag == f"{{{NS['p']}}}pic":
            kind, payload = 'picture', None
        else:
            continue
        yield kind, payload, node, identity, groups, hidden


def chart_data(archive, slide_part, chart, relations, members):
    chart_relation = relations.get(chart.get(f'{{{R}}}id'))
    chart_part = relationship_target(slide_part, chart_relation, members)
    if chart_part is None:
        return 'unresolved_chart_part'
    root = ET.fromstring(archive.read(chart_part))
    data = next((el for el in root.iter() if el.tag.rsplit('}', 1)[-1] == 'externalData'), None)
    if data is None:
        return 'no_workbook_reference'
    rel = part_relationships(archive, chart_part, members).get(data.get(f'{{{R}}}id'))
    if rel is not None and rel.get('TargetMode') == 'External':
        return 'external_attachment'
    embedded = relationship_target(chart_part, rel, members)
    if embedded and Path(embedded).suffix.lower() in ('.xlsx', '.xlsm', '.xlsb', '.xls'):
        return 'embedded_workbook'
    return 'unresolved_workbook'


def page_hint(root, objects):
    counts = Counter(kind for kind, _, _, _, _, hidden in objects if not hidden)
    title = None
    first_text = None
    centered_title = False
    for kind, payload, node, _, _, hidden in objects:
        if kind != 'text' or hidden:
            continue
        ph = placeholder(node)
        ph_type = ph.get('type') if ph is not None else None
        text = ' '.join(authored_text(payload).split())
        if text:
            first_text = first_text or text
            if ph_type in TITLE_TYPES:
                title = title or text
        centered_title = centered_title or ph_type == 'ctrTitle'
    name = root.find('p:cSld', NS).get('name')
    if counts['native_chart'] or counts['native_table']:
        role = 'data'
    elif centered_title:
        role = 'title_page'
    elif counts['picture'] and counts['text'] <= 1:
        role = 'image_led'
    elif counts['text']:
        role = 'text_content'
    else:
        role = 'inspect_render'
    return {
        'title_hint': (title or name or first_text or '')[:100],
        'role_hint': role,
        'hidden': root.get('show') in ('0', 'false'),
        'visible_counts': dict(counts),
    }


def slot_details(archive, part, objects, members):
    layouts = layout_placeholders(archive, part, members)
    relations = part_relationships(archive, part, members)
    slots = []
    for kind, payload, node, identity, groups, hidden in objects:
        ph = placeholder(node)
        row = {
            'shape_id': identity.get('id'),
            'shape_name': identity.get('name'),
            'group_ids': list(groups),
            'hidden': hidden,
            'kind': kind,
            'bounds_pt': slot_bounds(node, ph, layouts),
        }
        if ph is not None:
            row['placeholder'] = dict(ph.attrib)
        if kind == 'text':
            row['current_text'] = authored_text(payload)
            row['explicit_font_sizes_pt'] = sorted({int(el.get('sz')) / 100 for el in payload.iter() if el.get('sz')})
            body_style = payload.find('a:bodyPr', NS)
            if body_style is not None:
                row['explicit_insets_pt'] = {
                    edge: points(body_style.attrib[key])
                    for edge, key in [('left', 'lIns'), ('right', 'rIns'), ('top', 'tIns'), ('bottom', 'bIns')]
                    if key in body_style.attrib
                }
        elif kind == 'native_chart':
            row['data_attachment'] = chart_data(archive, part, payload, relations, members)
        elif kind == 'native_table':
            row['rows'] = len(payload.findall('a:tr', NS))
            row['columns'] = len(payload.findall('a:tblGrid/a:gridCol', NS))
        slots.append(row)
    return slots


def inspect_template(path, *, detailed=False, pages=None):
    if path.suffix.lower() != '.pptx':
        raise ValueError(f'Expected a .pptx template: {path}')
    with path.open('rb') as source:
        with ZipFile(source) as archive:
            ids = ordered_slides(archive)
            selected = list(range(1, len(ids) + 1)) if pages is None else pages
            if not selected or any(page < 1 or page > len(ids) for page in selected):
                raise ValueError(f'Choose existing slide numbers from 1 to {len(ids)}: {path.name}')
            presentation = ET.fromstring(archive.read('ppt/presentation.xml'))
            size = presentation.find('p:sldSz', NS)
            members = set(archive.namelist())
            rows = []
            for page in selected:
                part = ids[page - 1]
                root = ET.fromstring(archive.read(part))
                objects = list(slide_objects(root))
                row = {'page': page, **page_hint(root, objects)}
                if detailed:
                    row['objects'] = slot_details(archive, part, objects, members)
                rows.append(row)
        source.seek(0)
        fingerprint = hashlib.file_digest(source, 'sha256').hexdigest()
    result = {'source': str(path.resolve()), 'sha256': fingerprint, 'page_count': len(ids), 'pages': rows}
    if size is not None:
        result['canvas_pt'] = {'width': points(size.attrib['cx']), 'height': points(size.attrib['cy'])}
    return result


def page_numbers(value):
    try:
        pages = [int(number) for number in value.split(',')]
    except ValueError as error:
        raise argparse.ArgumentTypeError('Supply comma-separated slide numbers, such as 1,3.') from error
    if min(pages) < 1 or len(set(pages)) != len(pages):
        raise argparse.ArgumentTypeError('Supply positive slide numbers without duplicates.')
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    index = commands.add_parser('index', help='Summarize the explicitly chosen templates for shortlisting')
    index.add_argument('--pptx', type=Path, action='append', required=True, help='Repeat for each selected template')
    inspect = commands.add_parser('inspect', help='List native slots on selected pages of one template')
    inspect.add_argument('--pptx', type=Path, required=True)
    inspect.add_argument('--pages', type=page_numbers, help='Comma-separated slide numbers')
    for command in (index, inspect):
        command.add_argument('--out', type=Path, required=True, help='New private JSON report')
    args = parser.parse_args()
    try:
        if args.action == 'index':
            report = {'schema': 1, 'templates': [inspect_template(path) for path in args.pptx]}
        else:
            report = {'schema': 1, **inspect_template(args.pptx, detailed=True, pages=args.pages)}
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open('x', encoding='utf-8') as file:
            json.dump(report, file, ensure_ascii=False, indent=2)
            file.write('\n')
    except (OSError, ValueError, KeyError, ET.ParseError, BadZipFile) as error:
        parser.exit(2, f'{error}\n')
    print(f'Local template {args.action} written to {args.out}')


if __name__ == '__main__':
    main()
