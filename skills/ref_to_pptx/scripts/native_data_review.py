"""Read the editable data actually written by the pinned PPT Master exporter."""

from decimal import Decimal, InvalidOperation
from io import BytesIO
import json
import math
import posixpath
import re
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

from project_state import Q, checked


REQUIRED = 'data-ref-to-pptx-native-data'
NS = {
    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'c': 'http://schemas.openxmlformats.org/drawingml/2006/chart',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    's': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
}
REL_ID = '{' + NS['r'] + '}id'
PLOTS = {
    'column': 'barChart', 'bar': 'barChart', 'line': 'lineChart', 'area': 'areaChart',
    'pie': 'pieChart', 'doughnut': 'doughnutChart', 'radar': 'radarChart',
}
CELL_RANGE = re.compile(r"(?:Sheet1|'Sheet1')!\$([A-Z]{1,3})\$([1-9][0-9]*)(?::\$\1\$([1-9][0-9]*))?")


def native_requirements(root, build, *, explicit=False):
    """Bind the opt-in intent and expected values to the reviewed SVGs."""
    markers = []
    required = False
    for page in build['pages']:
        svg = ET.parse(checked(root, page['svg'])).getroot()
        for node in svg.iter():
            kind = node.get('data-pptx-replace-with') or node.get('data-pptx-native')
            selection = node.get(REQUIRED)
            status = node.get('data-pptx-replacement-status') or node.get('data-pptx-native-status')
            if selection is not None:
                if selection != 'required' or kind not in ('chart', 'table') or status:
                    raise ValueError(f"Slide {page['id']}: {REQUIRED} requires an active chart/table marker")
                required = True
            if kind in ('chart', 'table') and not status:
                markers.append((page, node, kind))
    if not explicit and not required:
        return []
    if not markers:
        raise ValueError('Native chart/table export needs a marked chart or table')

    records = []
    names = set()
    for page, node, kind in markers:
        number, ident = page['page'], node.get('id')
        metadata = [child for child in node.findall(Q + 'metadata') if child.get('type') == 'application/json']
        if node.tag != Q + 'g' or not ident or len(metadata) != 1:
            raise ValueError(f"Slide {page['id']}: native data needs a named group and one JSON metadata child")
        payload = json.loads(metadata[0].text or '')
        if not isinstance(payload, dict):
            raise ValueError(f'Slide {number}, {ident}: native payload must be an object')
        name = payload.get('name') or ident
        if not isinstance(name, str) or not name.strip() or (number, name) in names:
            raise ValueError(f'Slide {number}, {ident}: native object name must be unique on the slide')
        names.add((number, name))
        try:
            if kind == 'chart':
                data = chart_expectations(payload)
            else:
                data = table_expectations(payload)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f'Slide {number}, {ident}: {exc}') from exc
        records.append({'page': number, 'page_id': page['id'], 'id': ident, 'name': name,
                        'kind': kind, 'data': data})
    return records


def chart_expectations(payload):
    kind = payload.get('type')
    if kind not in PLOTS or payload.get('source_package'):
        raise ValueError('Native data readback supports column, bar, line, area, pie, doughnut and radar charts')
    categories = payload.get('categories')
    series = payload.get('series')
    if not isinstance(categories, list) or not categories or not isinstance(series, list) or not series:
        raise ValueError('Specify chart categories and series')
    date_axis = payload.get('axes', {}).get('category', {}).get('kind') == 'date'
    categories = [finite_number(item) if date_axis else str(item) for item in categories]
    columns = []
    for index, column in enumerate(series, 1):
        values = column['values']
        if not isinstance(values, list) or len(values) != len(categories):
            raise ValueError('Every chart series must have one value per category')
        columns.append({'name': str(column.get('name') or f'Series {index}'),
                        'values': [None if v is None else finite_number(v) for v in values]})
    return {'type': kind, 'categories': categories, 'series': columns}


def table_expectations(payload):
    if payload.get('schema') != 'ppt-master.semantic-table.v2':
        raise ValueError('Native table readback requires ppt-master.semantic-table.v2')
    columns, rows = payload.get('columns', []), payload.get('rows', [])
    if not isinstance(columns, list) or not isinstance(rows, list) or any(not isinstance(row, list) for row in rows):
        raise ValueError('Provide native table rows, with an optional columns header')
    rows = ([columns] if columns else []) + rows
    if not rows or not max(map(len, rows)):
        raise ValueError('A native table needs rows and columns')
    width = max(map(len, rows))
    return {'rows': [[cell_text(cell) for cell in row] + [''] * (width - len(row)) for row in rows]}


def cell_text(cell):
    if not isinstance(cell, dict):
        return '' if cell is None else ' '.join(str(cell).split())
    if 'paragraphs' not in cell:
        value = cell.get('text')
        return '' if value is None else ' '.join(str(value).split())
    return ' '.join(' '.join(paragraph_text(p) for p in cell['paragraphs']).split())


def paragraph_text(paragraph):
    if isinstance(paragraph, str):
        return paragraph
    if 'text' in paragraph:
        return paragraph['text']
    return ''.join(run['text'] for run in paragraph['runs'])


def finite_number(value):
    try:
        number = float(Decimal(str(value)))
    except (InvalidOperation, OverflowError) as exc:
        raise ValueError(f'Invalid numeric chart data: {value!r}') from exc
    if not math.isfinite(number):
        raise ValueError(f'Invalid numeric chart data: {value!r}')
    return number


def related_part(package, part, ident, kind):
    rel_part = posixpath.join(posixpath.dirname(part), '_rels', posixpath.basename(part) + '.rels')
    rels = ET.fromstring(package.read(rel_part))
    matches = [rel for rel in rels if rel.get('Id') == ident and rel.get('TargetMode') != 'External'
               and rel.get('Type', '').endswith('/' + kind)]
    if len(matches) != 1:
        raise ValueError(f'Expected an internal {kind} relationship for {part}')
    return posixpath.normpath(posixpath.join(posixpath.dirname(part), matches[0].attrib['Target'])).lstrip('/')


def workbook_cells(raw):
    with ZipFile(BytesIO(raw)) as book:
        owner = 'xl/workbook.xml'
        root = ET.fromstring(book.read(owner))
        sheet = root.find('./s:sheets/s:sheet[@name="Sheet1"]', NS)
        if sheet is None:
            raise ValueError('Native chart workbook has no Sheet1')
        path = related_part(book, owner, sheet.get(REL_ID), 'worksheet')
        shared = []
        if 'xl/sharedStrings.xml' in book.namelist():
            pool = ET.fromstring(book.read('xl/sharedStrings.xml'))
            shared = [''.join(t.text or '' for t in entry.findall('.//s:t', NS)) for entry in pool]
        cells = {}
        for item in ET.fromstring(book.read(path)).findall('./s:sheetData/s:row/s:c', NS):
            value = item.findtext('s:v', namespaces=NS)
            kind = item.get('t', 'n')
            if kind == 's':
                value = shared[int(value)]
            elif kind == 'inlineStr':
                value = ''.join(t.text or '' for t in item.findall('./s:is//s:t', NS))
            elif kind == 'n' and value is not None:
                value = finite_number(value)
            cells[item.attrib['r']] = value
        return cells


def chart_data_matches(actual, expected):
    if isinstance(expected, float):
        # Excel stores a limited number of significant digits.
        return isinstance(actual, float) and math.isclose(actual, expected, rel_tol=1e-14)
    return actual == expected


def check_series_field(series, field, expected, cells):
    holder = series.find(f'c:{field}', NS)
    ref = holder.find('c:strRef', NS) if holder is not None else None
    number_ref = holder.find('c:numRef', NS) if holder is not None else None
    if (ref is None) == (number_ref is None):
        raise ValueError(f'Chart {field} has no unique reference to editable workbook data')
    numeric = ref is None
    ref = number_ref if numeric else ref
    match = CELL_RANGE.fullmatch(ref.findtext('c:f', default='', namespaces=NS))
    if not match:
        raise ValueError(f'Chart {field} does not refer to a supported workbook range')
    start = int(match[2])
    stop = int(match[3] or match[2])
    if stop - start + 1 != len(expected):
        raise ValueError(f'Chart {field} workbook range has the wrong length')
    stored = [cells.get(f'{match[1]}{row}') for row in range(start, stop + 1)]
    cache = ref.find('c:numCache' if numeric else 'c:strCache', NS)
    count = cache.find('c:ptCount', NS) if cache is not None else None
    if count is None or int(count.get('val', -1)) != len(expected):
        raise ValueError(f'Chart {field} cache has the wrong length')
    shown = {}
    for point in cache.findall('c:pt', NS):
        index = int(point.attrib['idx'])
        value = point.findtext('c:v', namespaces=NS)
        if index in shown or not 0 <= index < len(expected):
            raise ValueError(f'Chart {field} cache has an invalid data index')
        shown[index] = finite_number(value) if numeric and value is not None else value
    for index, value in enumerate(expected):
        if not chart_data_matches(shown.get(index), value) or not chart_data_matches(stored[index], value):
            raise ValueError(f'Chart {field} point {index + 1} differs from authored data in cache or workbook')


def verify_chart(package, slide_part, frame, expected):
    link = frame.find('./a:graphic/a:graphicData/c:chart', NS)
    if link is None:
        raise ValueError('Expected an editable native PowerPoint chart')
    chart_part = related_part(package, slide_part, link.get(REL_ID), 'chart')
    chart = ET.fromstring(package.read(chart_part))
    external = chart.find('c:externalData', NS)
    if external is None:
        raise ValueError('Native chart has no embedded editable workbook')
    book = related_part(package, chart_part, external.get(REL_ID), 'package')
    cells = workbook_cells(package.read(book))

    plot = chart.find(f"./c:chart/c:plotArea/c:{PLOTS[expected['type']]}", NS)
    if plot is None:
        raise ValueError('Native chart type differs from authored data')
    if expected['type'] in ('bar', 'column'):
        direction = plot.find('c:barDir', NS)
        if direction is None or direction.get('val') != ('bar' if expected['type'] == 'bar' else 'col'):
            raise ValueError('Native chart orientation differs from authored data')
    series = plot.findall('c:ser', NS)
    if len(series) != len(expected['series']):
        raise ValueError('Native chart has the wrong number of series')
    for actual, wanted in zip(series, expected['series'], strict=True):
        check_series_field(actual, 'tx', [wanted['name']], cells)
        check_series_field(actual, 'cat', expected['categories'], cells)
        check_series_field(actual, 'val', wanted['values'], cells)
    return {'series': len(series), 'categories': len(expected['categories'])}


def verify_table(frame, expected):
    table = frame.find('./a:graphic/a:graphicData/a:tbl', NS)
    if table is None:
        raise ValueError('Expected an editable native PowerPoint table')
    rows = []
    for row in table.findall('a:tr', NS):
        text = []
        for cell in row.findall('a:tc', NS):
            lines = [''.join(t.text or '' for t in paragraph.findall('.//a:t', NS))
                     for paragraph in cell.findall('a:txBody/a:p', NS)]
            text.append(' '.join(' '.join(lines).split()))
        rows.append(text)
    if rows != expected['rows']:
        raise ValueError('Native PowerPoint table cell contents differ from authored data')
    return {'rows': len(rows), 'columns': len(rows[0])}


def verify_native_objects(package, slides, requirements):
    reports = []
    for requirement in requirements:
        try:
            slide_part = slides[requirement['page'] - 1]
            root = ET.fromstring(package.read(slide_part))
            frames = []
            for frame in root.findall('.//p:graphicFrame', NS):
                prop = frame.find('./p:nvGraphicFramePr/p:cNvPr', NS)
                if prop is not None and prop.get('name') == requirement['name']:
                    frames.append(frame)
            if len(frames) != 1:
                raise ValueError('Expected one native object with this name; check for shape or image fallback')
            if requirement['kind'] == 'chart':
                details = verify_chart(package, slide_part, frames[0], requirement['data'])
            else:
                details = verify_table(frames[0], requirement['data'])
        except (BadZipFile, ET.ParseError, IndexError, KeyError, ValueError) as exc:
            raise ValueError(f"Slide {requirement['page_id']}, {requirement['id']}: {exc}") from exc
        reports.append({key: value for key, value in requirement.items() if key != 'data'} | details)
    return reports
