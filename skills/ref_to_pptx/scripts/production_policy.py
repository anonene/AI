"""Validate declared production depth and independent per-page review scope."""
FIELDS=('detail_focus','composition_check','image_integration','reuse_and_variation')
DENSITY_PROTOCOL = 'page-density-v1'
DENSITY_MODES = {'information': '信息页', 'poster': '海报页', 'quiet': '有意留白'}
POSTER_REVIEW_PROTOCOL = 'poster-review-v1'
POSTER_STUDY_FIELDS = (
    ('composition', '画面结构、阅读顺序与疏密'),
    ('background', '底色、材质与明暗'),
    ('imagery', '主体、裁幅与图像处理'),
    ('typography', '标题字形与全页文字层级'),
    ('layering', '叠放、遮挡与图文关系'),
)


def poster_review_applies(plan, slide):
    return (plan.get('brief', {}).get('presentation_intent') == 'poster-series'
            or slide.get('design', {}).get('editorial_poster') is True)


def independent_reviewer(reviewer, author):
    return (isinstance(reviewer, str) and bool(reviewer.strip())
            and isinstance(author, str) and bool(author.strip())
            and ' '.join(reviewer.split()).casefold() != ' '.join(author.split()).casefold())


def density_required(plan):
    production = plan.get('brief', {}).get('production') or {}
    return production.get('density_protocol') == DENSITY_PROTOCOL


def validate_page_density(plan, slide, requirements):
    density = slide.get('design', {}).get('density')
    field = f"{slide['id']}.design.density"
    if not isinstance(density, dict):
        raise ValueError(field + ' needs a page-specific density plan')
    mode = density.get('mode')
    if not isinstance(mode, str) or mode not in DENSITY_MODES:
        raise ValueError(field + '.mode must be information, poster or quiet')
    keys = ['focus', 'visual_plan', 'balance']
    if mode == 'quiet':
        keys.append('quiet_reason')
    for key in keys:
        if not isinstance(density.get(key), str) or not density[key].strip():
            raise ValueError(field + '.' + key + ' needs a concrete page decision')
    support = density.get('support', [])
    if not isinstance(support, list) or any(not isinstance(item, str) or not item.strip()
                                            for item in support):
        raise ValueError(field + '.support needs concrete supporting roles')
    roles = [' '.join(text.split()).casefold() for text in [density['focus'], *support]]
    if len(roles) != len(set(roles)):
        raise ValueError(field + ' repeats the same primary or supporting role')
    if mode in ('information', 'poster') and (not support or not slide.get('visuals')):
        raise ValueError(field + ' needs a supporting role and a planned visual; '
                         'use quiet only with a user request or a qualifying user-designated reference')
    if mode == 'quiet':
        validate_quiet_basis(plan, slide, requirements, density.get('quiet_basis'))


def validate_quiet_basis(plan, slide, requirements, basis):
    field = f"{slide['id']}.design.density.quiet_basis"
    ident = basis.get('id') if isinstance(basis, dict) else None
    if not isinstance(ident, str) or not ident.strip():
        raise ValueError(field + ' needs an ID for a user requirement or user-designated reference')
    if basis.get('kind') == 'user':
        requirement = requirements.get(ident, {})
        if requirement.get('origin') != 'user' or (
                requirement.get('scope') == 'pages' and ident not in slide['requirements']):
            raise ValueError(field + ' must cite a user requirement applying to this page')
    elif basis.get('kind') == 'reference':
        selection = plan.get('reference_selection', {})
        observations = selection.get('observations')
        observed = observations.get(ident) if isinstance(observations, dict) else None
        if (ident not in selection.get('user_references', [])
                or ident not in slide.get('reference_use', {}).get('pages', [])
                or not isinstance(observed, str) or not observed.strip()):
            raise ValueError(field + ' must cite an observed reference page designated by the user')
    else:
        raise ValueError(field + '.kind must be user or reference')


def validate_production(plan):
    production=plan.get('brief',{}).get('production')
    if production is None:
        return None  # Existing projects retain their established workflow.
    if production.get('mode') not in ('standard','refined'):
        raise ValueError('Production mode must be standard or refined; neither lowers the quality floor')
    if not isinstance(production.get('basis'),str) or not production['basis'].strip():
        raise ValueError('Production depth needs the brief-based reason')
    if production.get('review_protocol')!='per-page-v1':
        raise ValueError('New production plans require per-page-v1 review')
    if production.get('density_protocol') not in (None, DENSITY_PROTOCOL):
        raise ValueError('Unknown page density review protocol')
    for slide in plan['slides']:
        details=slide.get('design',{}).get('finish_plan',{})
        for field in FIELDS:
            if not isinstance(details.get(field),str) or not details[field].strip():
                raise ValueError(f"{slide['id']} needs design.finish_plan.{field}")
    return production

def check_review_scope(plan,pages):
    production=validate_production(plan)
    if production and len(pages)!=1:
        raise ValueError('per-page-v1: inspect and record one page at a time with a page-specific observation')
