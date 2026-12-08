"""Validate a presentation plan and write its readable outline and material record."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from content_gate import poster_study_lines
from grounded_images import review_rows as photo_review_rows, source_kinds
from review_archive import DIRECTORY as REVIEW_HISTORY
from production_policy import DENSITY_MODES, density_required, validate_page_density, validate_production
from visual_system import page_style, validate_profile, visual_outline

PERMISSIONS = ('external_facts', 'external_images', 'generated_images')
KINDS = {'supplied', 'external', 'generated', 'derived'}
REFERENCE_USE_MODES = {'direct': '沿用构图', 'adapt': '按内容改编', 'extend': '同风格新构图'}
REFERENCE_EVIDENCE_PROTOCOL = 'reference-detail-v2'
STUDY_FIELDS = (
    ('reference_breakdown', '参考拆解与关键关系'),
    ('spatial_map', '区块坐标与图文关系'),
    ('type_system', '实际文案与字体层级'),
    ('background_and_light', '背景分层与光影'),
    ('asset_decisions', '素材适配与编辑边界'),
    ('adaptation', '保留项与内容适配'),
    ('failure_checks', '本页失败判据与复核方法'),
    ('claim_and_evidence', '结论与证据对应'),
    ('figure_integrity', '图表语义与保真条件'),
    ('reading_hierarchy', '阅读层级与比较关系'),
)
LAYER_CARRIERS = {
    'text': '可编辑文字',
    'native': '原生形状或对象',
    'picture': '独立图片',
}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def nonempty(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{label} must be concrete, nonempty text')


def index(rows, label):
    if not isinstance(rows, list):
        raise ValueError(f'{label} must be a list')
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f'{label} entries must be objects')
        nonempty(row.get('id'), f'{label}.id')
        if row['id'] in result:
            raise ValueError(f'Duplicate {label} ID: {row["id"]}')
        result[row['id']] = row
    return result


def permissions(plan, slide_id):
    result = {key: plan['policy'][key] for key in PERMISSIONS}
    for override in plan['policy'].get('overrides', []):
        if override['slide'] == slide_id:
            result.update(override['allow'])
    return result


def validate_reference_selection(plan):
    selection = plan.get('reference_selection')
    evidence_required = plan['brief'].get('design_protocol') == REFERENCE_EVIDENCE_PROTOCOL
    if 'reference_selection' not in plan:
        if evidence_required or any('reference_use' in slide for slide in plan['slides']):
            raise ValueError('Reference-led design needs a reference_selection catalogue')
        return
    if not isinstance(selection, dict):
        raise ValueError('reference_selection must describe the chosen template')
    nonempty(selection.get('basis'), 'reference_selection.basis')
    catalogue = selection.get('pages')
    if not isinstance(catalogue, dict) or not catalogue:
        raise ValueError('reference_selection.pages needs a reference ID and locator')
    for ref_id, locator in catalogue.items():
        nonempty(ref_id, 'reference ID')
        nonempty(locator, 'reference locator for ' + ref_id)
    designated = selection.get('user_references', [])
    if not isinstance(designated, list) or any(
        not isinstance(ref_id, str) or ref_id not in catalogue for ref_id in designated
    ):
        raise ValueError('reference_selection.user_references must name user-designated IDs from pages')
    if len(designated) != len(set(designated)):
        raise ValueError('reference_selection.user_references repeats an ID')
    used_refs = set()
    for slide in plan['slides']:
        use = slide.get('reference_use')
        mode = use.get('mode') if isinstance(use, dict) else None
        if not isinstance(mode, str) or mode not in REFERENCE_USE_MODES:
            raise ValueError(slide['id'] + ' needs a reference_use mode')
        refs = use.get('pages')
        if not isinstance(refs, list) or (not refs and mode != 'extend'):
            raise ValueError(slide['id'] + ' needs reference page IDs or an explicit extension')
        seen = set()
        for ref_id in refs:
            if not isinstance(ref_id, str) or ref_id not in catalogue or ref_id in seen:
                raise ValueError(f"{slide['id']} has an unknown or repeated reference page: {ref_id}")
            seen.add(ref_id)
        used_refs.update(seen)
    if evidence_required:
        observations = selection.get('observations')
        if not used_refs or not isinstance(observations, dict):
            raise ValueError('reference-detail-v2 needs observed source pages in use')
        for ref_id in sorted(used_refs - observations.keys()):
            raise ValueError(f'Missing original-page observation for {ref_id}')
        for ref_id, observation in observations.items():
            if ref_id not in catalogue:
                raise ValueError(f'Observation refers to an unknown source page: {ref_id}')
            nonempty(observation, f'Original-page observation for {ref_id}')
            if observation.split() == catalogue[ref_id].split():
                raise ValueError(f'Original-page observation for {ref_id} repeats its locator')


def validate_claim_evidence(slide):
    field = slide['id'] + '.claim_evidence'
    records = index(slide.get('claim_evidence', []), field)
    for ident, claim in records.items():
        label = f'{field}.{ident}'
        nonempty(claim.get('claim'), label + '.claim')
        if 'qualification' in claim:
            nonempty(claim['qualification'], label + '.qualification')
        observations = claim.get('evidence')
        if not isinstance(observations, list) or not observations:
            raise ValueError(label + ' needs at least one located source observation')
        for observation in observations:
            if not isinstance(observation, dict) or observation.get('source') not in slide['sources']:
                raise ValueError(label + ' must use a declared source from this page')
            nonempty(observation.get('locator'), label + '.evidence.locator')
            nonempty(observation.get('observation'), label + '.evidence.observation')


def validate_layer_plan(slide):
    field = slide['id'] + '.design.layers'
    records = index(slide.get('design', {}).get('layers', []), field)
    for ident, layer in records.items():
        label = f'{field}.{ident}'
        nonempty(layer.get('build'), label + '.build')
        carrier = layer.get('carrier')
        if not isinstance(carrier, str) or carrier not in LAYER_CARRIERS:
            raise ValueError(label + '.carrier must be text, native or picture')
        if 'reference_region' in layer or 'observed' in layer:
            for key in ('reference_region', 'observed'):
                nonempty(layer.get(key), label + '.' + key)
        targets = layer.get('targets', [])
        if not isinstance(targets, list):
            raise ValueError(label + '.targets must be a list')
        for target in targets:
            nonempty(target, label + '.targets')


def validate(plan, *, photo_policy=False, source_base=None):
    if plan.get('schema') != 1:
        raise ValueError('Unsupported plan schema')
    brief = plan['brief']
    for key in ('title', 'audience', 'purpose', 'narrative'):
        nonempty(brief.get(key), 'brief.' + key)
    if brief.get('input_mode') not in ('broad_brief', 'detailed_brief', 'user_outline', 'existing_deck'):
        raise ValueError('Record how the user supplied the brief')
    protocol = brief.get('design_protocol')
    if protocol not in (None, 'reference-detail-v1', REFERENCE_EVIDENCE_PROTOCOL):
        raise ValueError('Unknown design study protocol')
    policy = plan['policy']
    nonempty(policy.get('basis'), 'policy.basis')
    for key in PERMISSIONS:
        if type(policy.get(key)) is not bool:
            raise ValueError('Explicit boolean permission required: ' + key)
    slides = index(plan['slides'], 'slides')
    if not slides:
        raise ValueError('The outline needs at least one page')
    if brief.get('page_count') is not None and brief['page_count'] != len(slides):
        raise ValueError('Outline does not match the requested page count')
    validate_reference_selection(plan)
    pilot = brief.get('pilot_review')
    if pilot is not None:
        if not isinstance(pilot, dict):
            raise ValueError('brief.pilot_review must be an object')
        if not isinstance(pilot.get('page_id'), str) or pilot['page_id'] not in slides:
            raise ValueError('brief.pilot_review.page_id must name a page in the outline')
        for key in ('basis', 'html', 'decisions', 'report'):
            nonempty(pilot.get(key), f'brief.pilot_review.{key}')
        if 'ppt' in pilot:
            nonempty(pilot['ppt'], 'brief.pilot_review.ppt')
    sources = index(plan.get('sources', []), 'sources')
    assets = index(plan.get('assets', []), 'assets')
    requirements = index(plan.get('requirements', []), 'requirements')
    for req in requirements.values():
        nonempty(req.get('text'), 'requirement.text')
        if req.get('origin') not in ('user', 'proposed') or req.get('scope') not in ('deck', 'pages'):
            raise ValueError('Requirement needs origin user/proposed and scope deck/pages')
    seen_overrides = set()
    for override in policy.get('overrides', []):
        slide = override.get('slide')
        if slide not in slides or slide in seen_overrides:
            raise ValueError('Unknown or duplicate policy override page')
        seen_overrides.add(slide)
        nonempty(override.get('basis'), 'override.basis')
        if not override.get('allow') or any(k not in PERMISSIONS or type(v) is not bool for k, v in override['allow'].items()):
            raise ValueError('Invalid page-scoped permissions')
    for source in sources.values():
        if source.get('kind') not in KINDS:
            raise ValueError('Unknown source kind')
        nonempty(source.get('locator'), 'source.locator')
        nonempty(source.get('rights'), 'source.rights')
        source_kinds(source['id'], sources)
    for asset in assets.values():
        nonempty(asset.get('description'), 'asset.description')
        source_kinds(asset['source'], sources)
        if asset.get('role') not in ('evidence', 'context', 'concept', 'decoration'):
            raise ValueError('Asset needs a meaningful role')
        value = asset.get('sha256')
        if value is not None and (not isinstance(value, str) or len(value) != 64 or any(c not in '0123456789abcdef' for c in value)):
            raise ValueError('Invalid asset SHA-256')
    covered = set()
    duration = 0
    for slide in slides.values():
        for key in ('title', 'purpose', 'message', 'layout'):
            nonempty(slide.get(key), slide['id'] + '.' + key)
        if not isinstance(slide.get('content'), list) or not slide['content']:
            raise ValueError('Each page needs concrete content')
        if brief.get('design_depth') == 'page-design' or 'design' in slide or 'reference_use' in slide:
            design = slide.get('design', {})
            for key in ('visual_hierarchy', 'typography', 'image_treatment', 'style_continuity', 'composition_reason'):
                nonempty(design.get(key), slide['id'] + '.design.' + key)
        for item in slide['content']:
            nonempty(item, 'page.content')
        study = slide.get('design', {}).get('study')
        if protocol or study is not None:
            if not isinstance(study, dict):
                raise ValueError(slide['id'] + ' needs a detailed design.study')
            required = slide.get('design', {}).get('study_required')
            known = {key for key, _label in STUDY_FIELDS}
            if not isinstance(required, list) or not required or len(set(required)) != len(required) or any(k not in known for k in required):
                raise ValueError(slide['id'] + ' needs applicable design.study_required fields')
            if not {'reference_breakdown', 'spatial_map', 'failure_checks'}.issubset(required):
                raise ValueError(slide['id'] + ' needs reference, spatial and failure checks')
            seen_sections = {}
            for key in required:
                nonempty(study.get(key), slide['id'] + '.design.study.' + key)
                if protocol == REFERENCE_EVIDENCE_PROTOCOL:
                    normalized = ' '.join(study[key].split())
                    if normalized in seen_sections:
                        raise ValueError(f"{slide['id']} copies the same study text into "
                                         f"{seen_sections[normalized]} and {key}")
                    seen_sections[normalized] = key
        if type(slide.get('seconds')) not in (int, float) or slide['seconds'] < 0:
            raise ValueError('Page timing must be nonnegative; use 0 for an untimed deck')
        duration += slide['seconds']
        for key in ('sources', 'requirements', 'visuals'):
            if not isinstance(slide.get(key), list):
                raise ValueError('Page needs a ' + key + ' list')
        validate_claim_evidence(slide)
        validate_layer_plan(slide)
        if density_required(plan) or 'density' in slide.get('design', {}):
            validate_page_density(plan, slide, requirements)
        for req in slide['requirements']:
            if req not in requirements:
                raise ValueError('Unknown requirement: ' + req)
            covered.add(req)
        allow = permissions(plan, slide['id'])
        for source in slide['sources']:
            kinds = source_kinds(source, sources)
            if 'generated' in kinds:
                raise ValueError('Generated imagery is not a factual source: ' + slide['id'])
            if 'external' in kinds and not allow['external_facts']:
                raise ValueError('External facts disallowed on ' + slide['id'])
        if not slide['visuals']:
            nonempty(slide.get('visual_rationale'), 'Reason for a text-only page')
        for visual in slide['visuals']:
            nonempty(visual.get('description'), 'visual.description')
            nonempty(visual.get('placement'), 'visual.placement')
            if visual.get('kind') == 'raster':
                if visual.get('asset') not in assets:
                    raise ValueError('Undeclared visual asset')
                asset = assets[visual['asset']]
                kinds = source_kinds(asset['source'], sources)
                if 'external' in kinds and not allow['external_images']:
                    raise ValueError('External image disallowed on ' + slide['id'])
                if 'generated' in kinds:
                    if not allow['generated_images']:
                        raise ValueError('Generated image disallowed on ' + slide['id'])
                    if asset['role'] == 'evidence':
                        raise ValueError('Generated image cannot be evidence')
            elif visual.get('kind') == 'native':
                for source in visual.get('sources', []):
                    kinds = source_kinds(source, sources)
                    if 'generated' in kinds or ('external' in kinds and not allow['external_facts']):
                        raise ValueError('Disallowed native visual source on ' + slide['id'])
            else:
                raise ValueError('Visual kind must be raster or native')
    missing = [r['id'] for r in requirements.values() if r['scope'] == 'pages' and r['id'] not in covered]
    if missing:
        raise ValueError('Requirements without a page: ' + ', '.join(missing))
    expected = brief.get('duration_seconds')
    if expected is not None and abs(duration - expected) > max(5, expected * .05):
        raise ValueError('Page timing does not fit the requested duration')
    for decision in plan.get('decisions', []):
        nonempty(decision.get('question'), 'decision.question')
        if decision.get('status') not in ('pending', 'resolved') or type(decision.get('required')) is not bool:
            raise ValueError('Decision needs status and required flag')
    validate_production(plan)
    photo_review_rows(plan, strict=photo_policy, base=source_base)
    return plan


def documents(plan, profile=None):
    validate(plan)
    families = validate_profile(profile)
    b = plan['brief']
    lines = [f'# {b["title"]}：逐页大纲', '', f'受众：{b["audience"]}', '', f'目的：{b["purpose"]}', '', f'主线：{b["narrative"]}', '', f'页数：{len(plan["slides"])}；预计讲述：{sum(s["seconds"] for s in plan["slides"]):g} 秒（0 表示不计时）', '', '## 需求覆盖', '']
    if b.get('production'):
        lines += ['', '制作深度：' + b['production']['mode'], '', '选择依据：' + b['production']['basis'], '']
    for req in plan.get('requirements', []):
        locations = '全稿' if req['scope'] == 'deck' else ', '.join(str(i) for i, s in enumerate(plan['slides'], 1) if req['id'] in s['requirements'])
        lines.append(f'- {req["id"]} [{req["origin"]}] {req["text"]} → {locations}')
    selection = plan.get('reference_selection')
    if selection:
        lines += ['', '## 模板选择', '', selection['basis']]
        if b.get('design_protocol') == REFERENCE_EVIDENCE_PROTOCOL:
            lines += ['', '## 原模板观察']
            for ref_id, locator in selection['pages'].items():
                if ref_id in selection['observations']:
                    lines += ['', f'### {ref_id}（{locator}）', '', selection['observations'][ref_id]]
        studies = selection.get('poster_studies', {})
        if studies:
            lines += ['', '## 原海报逐页详解', '']
            for ref_id, study in studies.items():
                lines.extend(poster_study_lines(ref_id, selection['pages'][ref_id], study))
                lines.append('')
    lines += visual_outline(profile, families)
    intake = plan.get('content_intake')
    if intake and intake.get('pages'):
        lines += ['', '## 制作前内容与大纲验收', '']
        for page in plan['slides']:
            row = intake['pages'][page['id']]
            lines += [f"- {page['id']}｜{row['observed_result']}"]
    pilot = b.get('pilot_review')
    if pilot:
        lines += ['', '## 单页试排记录', '', f"**试排页面** {pilot['page_id']}，{pilot['basis']}", '', '**HTML 自查** ' + pilot['html']]
        if 'ppt' in pilot:
            lines += ['', '**单页 PPT 复核** ' + pilot['ppt']]
        lines += ['', '**写回整稿** ' + pilot['decisions'], '', '**验收记录** ' + pilot['report']]
    for i, s in enumerate(plan['slides'], 1):
        style = page_style(s, families)
        lines += ['', f'## 第 {i} 页｜{s["title"]}', '', f'页面 ID：{s["id"]}；讲述时间：{s["seconds"]:g} 秒', '', f'目的：{s["purpose"]}', '', f'核心信息：{s["message"]}', '', '### 页面文字与内容', ''] + ['- ' + text for text in s['content']]
        if style is not None:
            roles = '、'.join(style['roles'])
            text = f"**页型** {style['family']}"
            if roles:
                text += f'，共用字级 {roles}'
            lines += ['', text]
        lines += ['', '### 图表与图片安排', '']
        for v in s['visuals']:
            lines.append(f'- {v["description"]}；位置：{v["placement"]}；素材/依据：{v.get("asset") or ", ".join(v.get("sources", [])) or "原生表达"}')
        if not s['visuals']:
            lines.append(s['visual_rationale'])
        lines += ['', f'布局与阅读顺序：{s["layout"]}', '', '内容来源：' + (', '.join(s['sources']) or '无外部事实主张'), '', f'讲述重点：{s.get("speaker_focus", s["message"])}', '', f'过渡：{s.get("transition", "本页收束")}', '', '落实要求：' + ', '.join(s['requirements'])]
        if s.get('design'):
            lines += ['', '### 本页设计方案', '']
            if selection:
                use = s['reference_use']
                locators = [f"{ref_id}（{selection['pages'][ref_id]}）" for ref_id in use['pages']]
                location = '、'.join(locators) if locators else '沿用全稿风格，模板无对应构图'
                lines += ['模板用法：' + REFERENCE_USE_MODES[use['mode']], '', '参考定位：' + location, '']
            for key, label in [('visual_hierarchy','视觉重心与阅读顺序'), ('typography','字体与文字位置'), ('image_treatment','图片处理与保护内容'), ('style_continuity','参考风格的保留与拓展'), ('composition_reason','本页采用这种构图的理由')]:
                lines += [label + '：' + s['design'][key], '']
            density = s['design'].get('density')
            if density:
                lines += ['### 本页密度与留白', '', f"**{DENSITY_MODES[density['mode']]}** {density['focus']}", '']
                lines += ['- ' + item for item in density.get('support', [])]
                lines += ['', '**图形安排** ' + density['visual_plan'], '', '**主次与空间** ' + density['balance'], '']
                if density['mode'] == 'quiet':
                    basis = density['quiet_basis']
                    authority = '用户要求' if basis['kind'] == 'user' else '用户指定参考'
                    lines += [f"**简化依据** {authority} {basis['id']}。{density['quiet_reason']}", '']
            layers = s['design'].get('layers', [])
            if layers:
                lines += ['### 关键图层（从底向上）', '']
                declared = {target['id'] for target in (profile or {}).get('style_targets', [])
                            if i in target['pages']}
                for layer in layers:
                    if profile is not None and (missing := set(layer.get('targets', [])) - declared):
                        raise ValueError(f"{s['id']}.design.layers.{layer['id']} has unknown page style targets: "
                                         + ', '.join(sorted(missing)))
                    lines += [f"- **{layer['id']}**（{LAYER_CARRIERS[layer['carrier']]}） {layer['build']}"]
                    if 'reference_region' in layer:
                        lines += [f"  - 原稿 {layer['reference_region']}。{layer['observed']}"]
                    if layer.get('targets'):
                        lines += ['  - 对照目标 ' + '、'.join(layer['targets'])]
                lines.append('')
            integration_label=s['design'].get('finish_plan',{}).get('integration_label','背景与光影关系')
            for key, label in [('detail_focus','细节重点'), ('composition_check','本页重点复核'), ('image_integration',integration_label), ('reuse_and_variation','复用与变化')]:
                if key in s['design'].get('finish_plan',{}):
                    lines += [label + '：' + s['design']['finish_plan'][key], '']
            if s['design'].get('study'):
                for key, label in STUDY_FIELDS:
                    if key in s['design']['study']:
                        lines += ['### ' + label, '', s['design']['study'][key], '']
            poster_layout = s['design'].get('poster_layout')
            if poster_layout:
                lines += ['### 上屏文案、位置与排法', '']
                for group in poster_layout['text']:
                    region = ', '.join(str(value) for value in group['region'])
                    words = ' / '.join(s['content'][index - 1] for index in group['copy'])
                    lines += [f"- **{group['id']}｜{group['role']}** [{region}]。{words}",
                              f"  - 字体 {group['font']}。{group['font_reason']}。{group['setting']}。落位 {group['anchor']}。依据 {group['basis']}"]
                    if artwork := group.get('artwork_trial'):
                        lines.append(f'  - 独立艺术字试样 {artwork}。')
                    if sources := group.get('artwork_sources'):
                        lines.append(f"  - 原稿定制字组 {', '.join(sources)}。")
                for ident, exception in poster_layout.get('artwork_exceptions', {}).items():
                    lines.append(f"- 艺术字处理调整 {ident}。{exception['basis']}")
                lines += ['', '### 图形位置与前后关系', '', f"**背景** {poster_layout['background']}", '']
                for row in poster_layout['visuals']:
                    region = ', '.join(str(value) for value in row['region'])
                    visual = s['visuals'][row['visual'] - 1]['description']
                    lines += [f"- {visual} [{region}]。{row['treatment']}。{row['anchor']}。依据 {row['basis']}"]
                lines += ['', f"**叠放顺序** {poster_layout['layers']}", '', f"**构图依据** {poster_layout['basis']}", '',
                          f"**失败判据** {poster_layout['failure']}", '']
            poster_type = s['design'].get('poster_type')
            if poster_type:
                lines += ['### 原参考小字与本页处理', '']
                for ref_id, source in poster_type.items():
                    for group in source['groups']:
                        region = ', '.join(str(value) for value in group['region'])
                        lines += [f"- **{ref_id} / {group['id']}** [{region}]。{group['role']}。{group['traits']}。{group['layout']}。{group['anchor']}",
                                  f"  - 本页处理。{group['treatment']}"]
                        if group['copy']:
                            words = ' / '.join(s['content'][index - 1] for index in group['copy'])
                            lines += [f"  - 文案为「{words}」。目标 {group['target']}。{group['failure']}"]
                        else:
                            lines += [f"  - 省略理由。{group['omission_reason']}"]
                    if not source['groups']:
                        lines += [f"- **{ref_id}**。{source['none_visible']}"]
                lines.append('')
    lines += ['', '## 来源定位索引', '']
    for source in plan.get('sources', []):
        lines.append(f'- {source["id"]}：{source["locator"]}')
    record = [f'# {b["title"]}：素材与待确认事项', '', '本文件是制作记录，不作为幻灯片正文。', '', '## 素材边界', '', '```json', json.dumps(plan['policy'], ensure_ascii=False, indent=2), '```', '', '## 制作假设', '']
    record += ['- ' + item for item in b.get('assumptions', [])] or ['无额外假设。']
    record += ['', '## 来源', '']
    for source in plan.get('sources', []):
        record += [f'### {source["id"]}', '', f'类型：{source["kind"]}', '', f'定位：{source["locator"]}', '', f'使用依据：{source["rights"]}', '', f'说明：{source.get("note", "")}', '', '派生自：' + ', '.join(source.get('parents', [])), '']
        if photo := source.get('photo_base'):
            record += [f"实拍底图。{photo['subject']}。文件 `{photo['file']}`。SHA-256 `{photo['sha256']}`。", '']
        if edit := source.get('ai_edit'):
            record += [f"以实拍 `{edit['base']}` 为底图。工具 {edit['tool']}。实际处理 {edit['changes']}。", '',
                       '保留项。' + '、'.join(edit['preserve']) + '。', '']
    evidence_pages = [(i, s) for i, s in enumerate(plan['slides'], 1) if s.get('claim_evidence')]
    if evidence_pages:
        record += ['## 关键结论与证据', '']
        for number, slide in evidence_pages:
            record += [f"### 第 {number} 页｜{slide['title']}", '']
            for claim in slide['claim_evidence']:
                record += [f"- **{claim['id']}** {claim['claim']}"]
                for row in claim['evidence']:
                    record += [f"  - 来源 {row['source']}，定位 {row['locator']}。{row['observation']}"]
                if claim.get('qualification'):
                    record += [f"  - 适用条件或待核差异。{claim['qualification']}"]
            record.append('')
    record += ['## 实际图片', '']
    for asset in plan.get('assets', []):
        record += [f'- {asset["id"]}：{asset["description"]}；来源 {asset["source"]}；用途 {asset["role"]}；SHA-256：{asset.get("sha256") or "待素材确定后绑定"}']
    record += ['', '## 待确认与已处理事项', '']
    for d in plan.get('decisions', []):
        record += [f'- [{d["status"]}] {d["question"]}；影响交付：{"是" if d["required"] else "否"}；方案/结论：{d.get("resolution", "待确认")}']
    if not plan.get('decisions'):
        record.append('无待确认事项。')
    return '\n'.join(lines) + '\n', '\n'.join(record) + '\n'


def read_profile(plan_path, profile_path=None):
    if profile_path is not None:
        return read(profile_path)
    sibling = plan_path.parent / 'style-profile.json'
    return read(sibling) if sibling.is_file() else None


def write_documents(path, profile_path=None):
    path = Path(path)
    outline, record = documents(read(path), read_profile(path, profile_path))
    (path.parent / 'outline.md').write_text(outline, encoding='utf-8')
    (path.parent / 'materials-and-decisions.md').write_text(record, encoding='utf-8')


def verify_poster_copy(svg, slide, prefix=''):
    layout = slide.get('design', {}).get('poster_layout')
    if not layout:
        return
    ns = '{http://www.w3.org/2000/svg}'
    inactive = {node for definitions in svg.iter(ns + 'defs') for node in definitions.iter()}
    nodes = {node.get('id'): node for node in svg.iter() if node.get('id') and node not in inactive}
    live = {node: ''.join(node.itertext()) for node in svg.iter(ns + 'text') if node not in inactive}
    live.update({node: node.get('aria-label', '') for node in svg.iter(ns + 'image')
                 if node not in inactive and node.get('data-ref-font-trial')})
    live = {node: words for node, words in live.items() if words.strip()}
    matched = set()
    for group in layout['text']:
        ident = group['id']
        holder = nodes.get(prefix + ident)
        if holder is None:
            raise ValueError(f"{slide['id']} text group {ident} is absent from the approved render; sync its outline before delivery")
        objects = [node for node in holder.iter() if node in live]
        actual = ''.join(live[node] for node in objects)
        expected = ''.join(slide['content'][index - 1] for index in group['copy'])
        if matched.intersection(objects) or ''.join(actual.split()) != ''.join(expected.split()):
            raise ValueError(f"{slide['id']} poster text group {ident} differs from the reviewed outline; "
                             'sync the approved text into the outline before delivery')
        matched.update(objects)
    if live.keys() - matched:
        raise ValueError(f"{slide['id']} has approved SVG text outside the saved poster groups; sync the outline before delivery")


def verify_build(root, final=False):
    root = Path(root)
    build = read(root / 'build.json')
    from delivery_scope import check as check_scope
    check_scope(root, build)
    path = root / 'project/plan.json'
    profile = read_profile(path)
    if not path.exists():
        if build.get('planning_required'):
            raise ValueError('Required project outline is missing')
        validate_profile(profile)
        return {'status': 'legacy-or-explicit-exemption'}
    plan = validate(read(path), photo_policy=build.get('photo_grounding_required', False))
    if build.get('reference_fidelity_sha256') or (root / 'project/reference-fidelity.json').is_file():
        from reference_fidelity import compiled_rows
        from content_gate import require_fidelity_items
        base, relations = compiled_rows(root, plan)
        if base is None:
            raise ValueError('The compiled reference-fidelity proof is missing')
        require_fidelity_items(plan, relations)
    from font_trials import check_svg as check_trial_fonts, validate_trials
    trials = validate_trials(plan, required=build.get('font_trials_required', False))
    edited_photos = photo_review_rows(plan) if build.get('photo_grounding_required') else {}
    if build.get('content_review_required') or edited_photos:
        from content_gate import require as require_content_review
        require_content_review(plan, poster_study_depth=build.get('poster_study_depth_required', False),
                               poster_lettering_required=build.get('poster_lettering_required', False),
                               poster_artwork_required=build.get('poster_artwork_required', False),
                               poster_copy_checklist_required=build.get('poster_copy_checklist_required', False),
                               photo_policy=build.get('photo_grounding_required', False),
                               archive=root / REVIEW_HISTORY if build.get('review_archive_required') or edited_photos else None)
    if [s['id'] for s in plan['slides']] != [s['id'] for s in build['pages']]:
        raise ValueError('Actual page order differs from the outline; update the affected plan entries')
    for filename, expected in zip(('outline.md', 'materials-and-decisions.md'), documents(plan, profile)):
        p = path.parent / filename
        if not p.exists() or p.read_text(encoding='utf-8') != expected:
            raise ValueError('Stale readable planning document: ' + filename)
    assets = index(plan.get('assets', []), 'assets')
    for spec, page in zip(plan['slides'], build['pages']):
        declared = {assets[v['asset']].get('sha256') for v in spec['visuals'] if v['kind'] == 'raster'}
        actual = set()
        svg = (root / page['svg']).resolve()
        current_svg = ET.parse(svg).getroot()
        check_trial_fonts(current_svg, svg.parent, trials, spec['id'], spec.get('font_review', {}),
                          slide_plan=spec, prefix=f"p{page['page']}-")
        for element in current_svg.iter('{http://www.w3.org/2000/svg}image'):
            href = element.get('href') or element.get('{http://www.w3.org/1999/xlink}href', '')
            asset_path = (svg.parent / href).resolve()
            if not asset_path.is_relative_to(root.resolve()) or not asset_path.is_file():
                raise ValueError('Image must be a local project file')
            actual.add(hashlib.sha256(asset_path.read_bytes()).hexdigest())
        if actual != declared:
            raise ValueError('Actual raster assets differ from page plan: ' + spec['id'])
    if final and any(d['status'] == 'pending' and d['required'] for d in plan.get('decisions', [])):
        raise ValueError('A required factual or material decision is pending; resolve it before final export')
    return {'status': 'passed', 'pages': len(plan['slides']), 'semantic_review': 'agent-owned'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    writer = sub.add_parser('write')
    writer.add_argument('--plan', type=Path, required=True)
    writer.add_argument('--profile', type=Path)
    writer.add_argument('--archive', type=Path, help='Review history if it is stored away from the plan')
    style_check = sub.add_parser('check-style')
    style_check.add_argument('--profile', type=Path, required=True)
    check = sub.add_parser('check')
    check.add_argument('--out', type=Path, required=True)
    check.add_argument('--final', action='store_true')
    args = parser.parse_args()
    if args.action == 'write':
        folder = args.plan.resolve().parent
        if not (folder.name == 'project' and (folder.parent / 'build.json').is_file()):
            from authoring_gate import outline_inputs
            outline_inputs(read(args.plan), folder, args.archive or folder / REVIEW_HISTORY)
        write_documents(args.plan, args.profile)
        print(json.dumps({'outline': str(args.plan.parent / 'outline.md'), 'materials': str(args.plan.parent / 'materials-and-decisions.md')}, ensure_ascii=False))
    elif args.action == 'check-style':
        profile = read(args.profile)
        families = validate_profile(profile)
        if families is None:
            raise ValueError('Add visual_system before drafting the page plan (see visual-system.md)')
        print('\n'.join(visual_outline(profile, families)).lstrip())
    else:
        print(json.dumps(verify_build(args.out, args.final), ensure_ascii=False))


if __name__ == '__main__':
    main()
