"""Build poster review rows from the reviewed original and the current page plan."""

SCAN_ZONES = ('top', 'left', 'center', 'right', 'bottom')
CHECKLIST_KEY = 'poster_checklist'

PAGE_CHECKS = {
    'small-copy-coverage': '从参考整页与已审大纲逐区追到实渲，无参考时从已审大纲核对。确认每处关键小字及组内行列均有实际承接或已批准的调整。',
    'small-copy-density': '对比整页各区的小字疏密、长短、方向与留白，确认画面未因少组、合组或短行变得过空。',
    'title-and-hierarchy': '核对主标题的具体字形、读序及和其他字组的主次。检查缺笔、误字、重影和替字。',
    'image-and-layers': '核对主图、背景、重要裁幅和叠放。指出基底、透明处理和遮挡的关键局部。',
    'render-integrity': '近看可读性、反差、换行、裁切、错位和重影。PPTX 对照 HTML 检查实际导出。',
}
GROUP_CHECKS = {
    'copy': '逐字核对新稿文案，逐行数行或列，看有没有漏行、缩掉解释或遗漏角色。',
    'lettering': '看原稿与实渲的字形、宽窄、笔画反差、字重和组内字体组合。',
    'spacing': '比较起线、长短、字距、行距、组间距离及疏密。',
    'anchor': '确认这一组所在的画面区域、相邻字组、对齐边、图像锚点和叠放关系。',
}


def small_copy_groups(plan, reference_id):
    studies = (plan.get('reference_selection') or {}).get('poster_studies', {})
    return {group['id']: group for group in studies.get(reference_id, {}).get('lettering', [])
            if group.get('small_copy') is True}


def rows_for_slide(plan, slide):
    """Give reviewers the expected comparisons, including approved omissions."""
    rows = {key: {'check': criterion} for key, criterion in PAGE_CHECKS.items()}
    design = slide.get('design') or {}
    placements = design.get('poster_layout', {}).get('text', [])
    for ref_id, source in design.get('poster_type', {}).items():
        catalog = small_copy_groups(plan, ref_id)
        for group in source['groups']:
            ident = group['id']
            original = catalog[ident]
            copy = group['copy']
            scope = {'original': {'ref': ref_id, 'id': ident, 'region': original['region'], 'sample': original['sample'],
                                  'anchor': original['anchor'], 'lines': original['small_copy_lines'],
                                  'styles': original['styles'],
                                  'spacing': [original['tracking'], original['leading'], original['group_gap']]}}
            if not copy:
                rows[f'{ref_id}:{ident}:omission'] = {**scope, 'check': '核对批准的省略理由和成稿疏密。',
                                                    'reason': group['omission_reason']}
                continue
            scope['planned'] = {'words': [slide['content'][index - 1] for index in copy], 'lines': group['lines'],
                                'anchor': group['anchor'], 'layout': group['layout'], 'failure': group['failure'],
                                'lettering': group['traits'], 'treatment': group['treatment'],
                                'regions': [item['region'] for item in placements if set(copy).intersection(item['copy'])]}
            if group.get('compression_reason'):
                scope['planned']['compression_reason'] = group['compression_reason']
            for check, criterion in GROUP_CHECKS.items():
                rows[f'{ref_id}:{ident}:{check}'] = {**scope, 'check': criterion}
            rows[f'{ref_id}:{ident}:copy']['expected_lines'] = group['lines']
    return rows
