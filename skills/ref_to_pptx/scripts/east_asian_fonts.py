"""Carry opted-in SVG title fonts into the actual native DrawingML text."""
from collections import Counter
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from project_state import Q
from verify_pptx import A, P, ordered_slides

MARKER = 'data-east-asian-font'


def _native_name(node):
    return node.get('data-pptx-shape-name', '').strip() or node.get('id', '').strip()


def requested_fonts(root, pages):
    selections = {}
    for page in pages:
        svg = ET.parse(root / page['svg']).getroot()
        names = Counter(_native_name(node) for node in svg.iter(Q + 'text'))
        for node in svg.iter():
            if MARKER not in node.attrib:
                continue
            name = _native_name(node)
            family = node.get(MARKER).strip()
            first_face = node.get('font-family', '').split(',')[0].strip().strip("'\"")
            if node.tag != Q + 'text' or not node.get('id') or not family or family.casefold() != first_face.casefold():
                raise ValueError(f'{MARKER} requires an identified SVG text element with the same explicit first font family')
            if names[name] != 1:
                raise ValueError(f'{MARKER} requires a unique native shape name; found {name!r} on slide {page["page"]}')
            selections.setdefault(page['page'], {})[name] = family
    return selections


def preserve_fonts(pptx, selections):
    if not selections:
        return

    # lxml preserves namespace prefixes referenced by mc:Ignorable in Office XML.
    from lxml import etree

    ns = {'p': P, 'a': A}
    text_style_tags = tuple(f'{{{A}}}{tag}' for tag in ('rPr', 'defRPr', 'endParaRPr'))
    after_east_asian = {f'{{{A}}}{tag}' for tag in ('cs', 'sym', 'hlinkClick', 'hlinkMouseOver', 'extLst')}
    east_asian = f'{{{A}}}ea'
    temporary_path = None
    try:
        with ZipFile(pptx) as source:
            slide_parts = ordered_slides(source)
            replacements = {}
            for page, expected in selections.items():
                part = slide_parts[page - 1]
                parser = etree.XMLParser(resolve_entities=False, no_network=True)
                slide = etree.fromstring(source.read(part), parser)
                for name, family in expected.items():
                    bodies = slide.xpath(
                        './/p:sp[p:nvSpPr/p:cNvPr/@name=$name]/p:txBody',
                        namespaces=ns, name=name,
                    )
                    if len(bodies) != 1 or not bodies[0].findall('.//a:r/a:rPr', ns):
                        raise ValueError(f'Expected one native text shape for {name} on slide {page}')
                    for properties in bodies[0].iter(*text_style_tags):
                        face = properties.find(east_asian)
                        if face is None:
                            face = etree.Element(east_asian)
                            position = next((i for i, child in enumerate(properties) if child.tag in after_east_asian), len(properties))
                            properties.insert(position, face)
                        face.set('typeface', family)
                replacements[part] = etree.tostring(slide, encoding='UTF-8', xml_declaration=True, standalone=True)

            with NamedTemporaryFile(dir=pptx.parent, suffix='.pptx', delete=False) as temporary:
                temporary_path = Path(temporary.name)
                with ZipFile(temporary, 'w') as dest:
                    dest.comment = source.comment
                    for info in source.infolist():
                        if info.filename in replacements:
                            dest.writestr(info, replacements[info.filename])
                        else:
                            with source.open(info) as reader, dest.open(info, 'w') as writer:
                                shutil.copyfileobj(reader, writer)
        temporary_path.replace(pptx)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
