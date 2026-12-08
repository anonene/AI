"""Compare scoped visual patches in HTML and apply the selected version."""
import argparse
import base64
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from project_state import Q, checked, digest, read, save, sha, verify_manifest
from revise_project import apply_prepared, prepare


def required_string(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{name} needs nonempty text')
    return value.strip()


def text_with_line_breaks(node):
    parts = [node.text or '']
    for child in node:
        if child.tag == Q + 'tspan' and child.get('x') is not None and ('y' in child.attrib or 'dy' in child.attrib):
            parts.append('\n')
        parts.extend((text_with_line_breaks(child), child.tail or ''))
    return ''.join(parts)


def slide_text(svg):
    result = []
    for node in svg.iter(Q + 'text'):
        text = text_with_line_breaks(node)
        # A line break between CJK characters does not introduce a word separator.
        text = re.sub(r'(?<=[\u2E80-\u9FFF])\n(?=[\u2E80-\u9FFF])', '', text)
        result.append((node.get('id'), ' '.join(text.split())))
    return tuple(result)


def image_url(svg):
    data = base64.b64encode(svg.encode('utf-8')).decode('ascii')
    return 'data:image/svg+xml;base64,' + data


def revision_digest(root, revision):
    return digest({
        'previews': revision.previews,
        'files': {path.relative_to(root).as_posix(): sha256(data).hexdigest()
                  for path, data in revision.files.items()},
    })


def render_board(record, previews, pages):
    cards = []
    for variant in record['variants']:
        ident = variant['id']
        figures = []
        for page, svg in previews[ident].items():
            name = escape(pages[page]['name'])
            figures.append(
                f'<figure><img src="{image_url(svg)}" alt="第 {page} 页，{name}">'
                f'<figcaption>第 {page} 页 · {name}</figcaption></figure>'
            )
        cards.append(
            f'<article><header><h2>{escape(variant["label"])}</h2>'
            f'<p>{escape(variant["reason"])}</p></header>'
            + ''.join(figures)
            + f'<button type="button" data-choice="{ident}" aria-pressed="false">选择并保存</button></article>'
        )
    heading = '参考保真试稿' if record['mode'] == 'reference' else '设计方向试稿'
    title = escape(record['title'])
    board_id = record['id']
    return f'''<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  * {{ box-sizing:border-box }}
  body {{ margin:0; color:#18232a; background:#f4f5f2; font:16px/1.55 system-ui,sans-serif }}
  main {{ max-width:1600px; margin:auto; padding:clamp(16px,4vw,48px) }}
  h1 {{ font-size:clamp(26px,4vw,40px); margin:0 0 8px }}
  h2 {{ font-size:20px; margin:0 0 4px }}
  p {{ margin:0 0 12px }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr)); gap:20px; margin-top:20px }}
  article {{ display:flex; flex-direction:column; gap:12px; border:1px solid #c9cfca; padding:16px; background:#fff }}
  figure {{ margin:0 }}
  img {{ display:block; width:100%; height:auto; border:1px solid #d9dfda }}
  figcaption, #notice {{ font-size:14px; color:#42574e }}
  button {{ margin-top:auto; align-self:start; border:1px solid #23584a; color:#fff; background:#23584a; padding:8px 14px; font:inherit; cursor:pointer }}
  button[aria-pressed="true"] {{ outline:3px solid #6a9989; outline-offset:2px }}
</style>
<main>
  <h1>{title}</h1>
  <p>{heading} · {escape(record['focus'])}</p>
  <p id="notice" role="status">选择后保存选择文件，应用前可以继续切换。</p>
  <section class="grid">{''.join(cards)}</section>
</main>
<script>
  const buttons = document.querySelectorAll("button[data-choice]");
  for (const button of buttons) button.addEventListener("click", () => {{
    const choice = button.dataset.choice;
    const value = {{schema: 1, board_id: "{board_id}", choice}};
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2)], {{type: "application/json"}}));
    link.download = "choice-{board_id[:8]}-" + choice + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    for (const item of buttons) item.setAttribute("aria-pressed", String(item === button));
    document.querySelector("#notice").textContent = "已选择 " + button.closest("article").querySelector("h2").textContent;
  }});
</script>
</html>
'''


def create_board(root, spec_path, board):
    root, spec_path, board = root.resolve(), spec_path.resolve(), board.resolve()
    build = verify_manifest(root)
    pages = {row['page']: row for row in build['pages']}
    spec = read(spec_path)
    if not isinstance(spec, dict):
        raise ValueError('The comparison spec must be an object')
    mode = spec.get('mode')
    if mode not in ('reference', 'direction'):
        raise ValueError('Set mode to reference or direction')
    variants = spec.get('variants')
    if not isinstance(variants, list) or len(variants) < 2:
        raise ValueError('Supply at least two trial variants')

    record = {
        'schema': 1, 'base_digest': build['build_digest'], 'mode': mode,
        'title': required_string(spec.get('title'), 'title'),
        'focus': required_string(spec.get('focus'), 'focus'), 'variants': [],
    }
    previews = {}
    current = {}
    for variant in variants:
        if not isinstance(variant, dict):
            raise ValueError('Every variant must be an object')
        ident = required_string(variant.get('id'), 'variant.id')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', ident) or ident in previews:
            raise ValueError(f'Invalid or repeated variant ID: {ident}')
        patch = (spec_path.parent / required_string(variant.get('patch'), 'variant.patch')).resolve()
        original_hash = sha(patch)
        revision = prepare(root, patch, expected_patch_sha256=original_hash)
        rendered = revision.previews
        if previews and next(iter(previews.values())).keys() != rendered.keys():
            raise ValueError('Every variant must preview the same target pages')
        for number, svg in rendered.items():
            if number not in current:
                current[number] = slide_text(ET.parse(checked(root, pages[number]['svg'])).getroot())
            if slide_text(ET.fromstring(svg)) != current[number]:
                raise ValueError(f'Variant {ident} changes the authored text on page {number}')
        previews[ident] = dict(sorted(rendered.items()))
        try:
            patch_location = os.path.relpath(patch, board)
        except ValueError:
            patch_location = str(patch)
        record['variants'].append({
            'id': ident, 'label': required_string(variant.get('label'), 'variant.label'),
            'reason': required_string(variant.get('reason'), 'variant.reason'),
            'patch': patch_location, 'patch_sha256': original_hash,
            'revision_digest': revision_digest(root, revision),
        })

    if verify_manifest(root)['build_digest'] != record['base_digest']:
        raise ValueError('The project changed while previewing the variants')
    record['pages'] = sorted(current)
    record['id'] = digest(record)
    preview = render_board(record, previews, pages)
    board.mkdir(parents=True)
    save(board / 'comparison.json', record)
    (board / 'preview.html').write_text(preview, encoding='utf-8')
    return {'preview': str(board / 'preview.html'), 'pages': record['pages'], 'board_id': record['id']}


def apply_choice(root, board, choice=None, selection=None):
    root, board = root.resolve(), board.resolve()
    if (choice is None) == (selection is None):
        raise ValueError('Supply exactly one of choice or selection')
    record = read(board / 'comparison.json')
    if not isinstance(record, dict):
        raise ValueError('The comparison record is invalid; generate a new preview')
    expected_id = record.pop('id')
    if record.get('schema') != 1 or digest(record) != expected_id:
        raise ValueError('The comparison record changed; generate a new preview')
    if selection is not None:
        selected = read(selection)
        if not isinstance(selected, dict) or selected.get('schema') != 1 or selected.get('board_id') != expected_id:
            raise ValueError('The selection is for a different comparison')
        choice = selected.get('choice')
    if verify_manifest(root)['build_digest'] != record['base_digest']:
        raise ValueError('Project changed since the comparison; generate a current preview')

    variant = next((item for item in record['variants'] if item['id'] == choice), None)
    if variant is None:
        raise ValueError(f'Unknown trial variant: {choice}')
    patch = (board / variant['patch']).resolve()
    previewed_hash = variant['patch_sha256']
    revision = prepare(root, patch, expected_patch_sha256=previewed_hash)
    if revision_digest(root, revision) != variant['revision_digest']:
        raise ValueError('The selected content changed after preview')
    return apply_prepared(root, revision)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('create', help='Render two or more candidates without editing the project')
    choose = commands.add_parser('apply', help='Apply the selected reviewed revision to the authoring project')
    for command in (create, choose):
        command.add_argument('--out', type=Path, required=True, help='Current build directory')
        command.add_argument('--board', type=Path, required=True, help='Local comparison directory')
    create.add_argument('--spec', type=Path, required=True)
    selection = choose.add_mutually_exclusive_group(required=True)
    selection.add_argument('--choice')
    selection.add_argument('--selection', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'create':
            result = create_board(args.out, args.spec, args.board)
        else:
            result = apply_choice(args.out, args.board, args.choice, args.selection)
    except (OSError, TypeError, ValueError, KeyError, ET.ParseError) as error:
        parser.exit(2, f'{error}\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
