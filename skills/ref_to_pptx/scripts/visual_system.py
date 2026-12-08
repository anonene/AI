"""Check the deck's shared visual choices and display them in the design outline."""
import math
import re


def mapping(value, field):
    if not isinstance(value, dict):
        raise ValueError(f'{field} must be an object')
    return value


def require_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{field} needs a concrete description')


def valid_number(value, minimum):
    return type(value) in (int, float) and math.isfinite(value) and value >= minimum


def check_roles(roles, allowed, field):
    if not isinstance(roles, list) or any(not isinstance(role, str) for role in roles):
        raise ValueError(f'{field} must list named typography roles')
    if len(set(roles)) != len(roles):
        raise ValueError(f'{field} contains duplicate typography roles')
    unknown = set(roles) - allowed
    if unknown:
        raise ValueError(f"{field} contains unavailable roles: {', '.join(sorted(unknown))}")


def validate_profile(profile):
    if profile is None or 'visual_system' not in profile:
        return None

    system = mapping(profile['visual_system'], 'visual_system')
    for key in ('basis', 'viewing', 'spacing', 'imagery'):
        require_text(system.get(key), f'visual_system.{key}')

    canvas = profile.get('canvas')
    if not isinstance(canvas, list) or len(canvas) != 2 or not all(
        valid_number(value, 100) and value <= 10000 for value in canvas
    ):
        raise ValueError('canvas must give the source width and height')
    margins = mapping(profile.get('margins'), 'margins')
    for edge in ('left', 'right', 'top', 'bottom'):
        if not valid_number(margins.get(edge), 0):
            raise ValueError(f'margins.{edge} must be a nonnegative number')
    if margins['left'] + margins['right'] >= canvas[0] or margins['top'] + margins['bottom'] >= canvas[1]:
        raise ValueError('margins must leave usable content on the canvas')

    palette = mapping(profile.get('palette'), 'palette')
    color_use = mapping(system.get('color_use'), 'visual_system.color_use')
    if not palette or set(palette) != set(color_use):
        raise ValueError('visual_system.color_use must describe every palette role')
    for key, color in palette.items():
        if not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
            raise ValueError(f'palette.{key} needs a six-digit hex color')
        require_text(color_use[key], f'visual_system.color_use.{key}')

    typography = mapping(profile.get('typography'), 'typography')
    for role, spec in typography.items():
        field = f'typography.{role}'
        spec = mapping(spec, field)
        require_text(spec.get('family'), field + '.family')
        require_text(spec.get('use'), field + '.use')
        if 'latin_family' in spec:
            require_text(spec['latin_family'], field + '.latin_family')
        for key in ('size', 'line_height'):
            if not valid_number(spec.get(key), 1):
                raise ValueError(f'{field}.{key} needs a positive size in source units')
        weight = spec.get('weight')
        if type(weight) is not int or not 1 <= weight <= 1000:
            raise ValueError(f'{field}.weight needs a numeric font weight')
        ink = spec.get('ink')
        if not isinstance(ink, str) or ink not in palette:
            raise ValueError(f'{field}.ink must name a palette role')

    families = mapping(system.get('page_families'), 'visual_system.page_families')
    if not families:
        raise ValueError('visual_system.page_families needs the page families used in the deck')
    for key, family in families.items():
        field = f'visual_system.page_families.{key}'
        family = mapping(family, field)
        if family.get('mode') not in ('structured', 'expressive'):
            raise ValueError(f'{field}.mode must be structured or expressive')
        require_text(family.get('treatment'), field + '.treatment')
        check_roles(family.get('roles'), set(typography), field + '.roles')
        if family['mode'] == 'structured' and not family['roles']:
            raise ValueError(f'{field}.roles is required for structured pages')
    return families


def page_style(slide, families):
    field = f"{slide['id']}.page_style"
    if families is None:
        if 'page_style' in slide:
            raise ValueError(f'{field} needs a style profile with visual_system')
        return None
    style = mapping(slide.get('page_style'), field)
    key = style.get('family')
    if not isinstance(key, str) or key not in families:
        raise ValueError(f'{field}.family must name a page family in visual_system')
    family = families[key]
    check_roles(style.get('roles'), set(family['roles']), field + '.roles')
    if family['mode'] == 'structured' and not style['roles']:
        raise ValueError(f'{field}.roles must name the typography used on this page')
    return style


def table_row(*cells):
    return '| ' + ' | '.join(' '.join(str(cell).split()).replace('|', r'\|') for cell in cells) + ' |'


def visual_outline(profile, families):
    if families is None:
        return []
    system = profile['visual_system']
    margins = profile['margins']
    width, height = profile['canvas']
    lines = [
        '', '## 全稿视觉规范', '',
        '**设计依据** ' + system['basis'], '',
        '**观看条件** ' + system['viewing'], '',
        f"**画布与版心** {width:g} × {height:g}（源单位），边距为左 {margins['left']:g} / 右 {margins['right']:g} / 上 {margins['top']:g} / 下 {margins['bottom']:g}", '',
        '**对齐与间距** ' + system['spacing'], '',
        '**图像与图件** ' + system['imagery'], '',
        '### 色彩', '',
        *[f"- {key} {color}｜{system['color_use'][key]}" for key, color in profile['palette'].items()],
        '', '### 共用字级', '',
    ]
    if profile['typography']:
        lines += [
            '| 角色 | 字体 | 字号 | 字重 | 行距 | 墨色 | 用途 |',
            '| --- | --- | --- | --- | --- | --- | --- |',
        ]
        for key, role in profile['typography'].items():
            family = role['family']
            if role.get('latin_family'):
                family += f" / {role['latin_family']}（拉丁字形）"
            lines.append(table_row(
                key, family, f"{role['size']:g}", role['weight'],
                f"{role['line_height']:g}", role['ink'], role['use'],
            ))
    else:
        lines.append('各页按画面确定展示文字。')
    lines += ['', '### 页型与适用范围', '']
    for key, family in families.items():
        mode = '信息页规范' if family['mode'] == 'structured' else '独立展示构图'
        roles = '、'.join(family['roles'])
        role_note = f'，可用共用字级 {roles}' if roles else ''
        lines.append(f"- {key}｜{mode}{role_note}｜{family['treatment']}")
    return lines
