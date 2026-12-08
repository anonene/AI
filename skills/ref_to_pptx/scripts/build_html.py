"""Initialize once from authored SVGs and refresh without redesign."""
import argparse,copy,html,json,os,re,shutil
from pathlib import Path
import xml.etree.ElementTree as E
from project_state import Q,read,save,sha,refresh,validate_svg
from plan_project import validate as validate_plan, write_documents
from visual_system import page_style, validate_profile
from content_gate import poster_reference_ids, reference_ids, require as require_content_review
from font_trials import check_svg as check_trial_fonts, validate_trials
from grounded_images import review_rows as photo_review_rows
from production_policy import POSTER_REVIEW_PROTOCOL, poster_review_applies
from reference_fidelity import enabled as fidelity_enabled
from type_peers import verify_svg_peers
from style_review import targets as validate_style_targets
from delivery_scope import validate as validate_scope, roster as check_roster
from review_archive import DIRECTORY as REVIEW_HISTORY, copy_content_history, copy_pilot_history, require_expansion
from workflow_version import current_version
def initialize(spec_path,out):
    spec=read(spec_path);base=spec_path.parent
    profile=read(base/spec['profile']);canvas=profile.get('canvas')
    if not isinstance(canvas,list) or len(canvas)!=2 or any(not isinstance(x,(int,float)) or x<100 or x>10000 for x in canvas):raise ValueError('Profile needs a positive two-dimensional canvas')
    families=validate_profile(profile)
    if families is None and not profile.get('typography'):raise ValueError('Profile must declare typography roles')
    if profile.get('evidence') and not profile.get('style_targets'):
        raise ValueError('Reference-led projects need concrete style_targets before the pilot (see style-fidelity.md)')
    style_targets = validate_style_targets(profile)
    if profile.get('style_targets'):
        profile['review_protocol']='reference-pair-v1'
    if out.exists() and any(out.iterdir()):raise ValueError('Use an empty output directory; use --refresh for an existing project')
    slides=spec.get('slides',[])
    if not slides:raise ValueError('No slides supplied')
    scope=validate_scope(read(base/spec['scope'])) if spec.get('scope') else {
        'schema':1,'page_ids':[s.get('id',f'slide-{i:02}') for i,s in enumerate(slides,1)],
        'basis':'Initial full-deck authoring roster; agent must reconcile it with the user request before authoring.'}
    check_roster(scope,[{'id':s.get('id',f'slide-{i:02}')} for i,s in enumerate(slides,1)])
    plan_path=(base/spec['plan']).resolve() if spec.get('plan') else None
    poster_intent = spec.get('presentation_intent') == 'poster-series' or 'poster' in (families or {})
    if not plan_path and (poster_intent or style_targets or not str(spec.get('planning_waiver','')).strip()):
        raise ValueError('First save the detailed outline; provide plan in the spec (see brief-and-outline.md)')
    content_review_required = False
    archive_required = False
    expansion = None
    strict_reference = False
    trials = None
    if plan_path:
        plan=validate_plan(read(plan_path), photo_policy=True)
        strict_reference = fidelity_enabled(plan)
        posters = {slide['id'] for slide in plan['slides'] if poster_review_applies(plan, slide)}
        if poster_intent and not posters:
            raise ValueError('Identify the poster pages in the plan before building the preview')
        standard_review = families is not None or bool(posters) or bool(reference_ids(plan))
        edited_photos = photo_review_rows(plan)
        content_review_required = standard_review or bool(edited_photos)
        if content_review_required:
            require_content_review(plan, plan_path.parent, for_new_build=True)
            archive_required = plan.get('content_intake', {}).get('review_protocol') == 'independent-v1'
        if (posters or strict_reference) and len(slides) > 1:
            expansion = require_expansion(plan_path.parent / REVIEW_HISTORY, plan, base=plan_path.parent)
        trials=validate_trials(plan, plan_path.parent, required=(
            standard_review and plan['brief']['input_mode'] != 'existing_deck'
        ))
        if profile.get('style_targets') and plan['brief'].get('design_depth')!='page-design':
            raise ValueError('Reference-led authoring needs a page-design outline before SVGs (see brief-and-outline.md)')
        if [s['id'] for s in plan['slides']]!=[s.get('id',f'slide-{i:02}') for i,s in enumerate(slides,1)]:
            raise ValueError('Slide order must match the detailed outline')
        for page, slide in enumerate(plan['slides'], 1):
            page_style(slide, families)
            if slide['id'] in posters and slide.get('reference_use', {}).get('pages'):
                page_targets = {ident for ident, target in style_targets.items() if page in target['pages']}
                if not page_targets:
                    raise ValueError(f"{slide['id']} needs page-specific reference style targets before the pilot")
                group_targets = {group['target'] for source in slide['design']['poster_type'].values()
                                 for group in source['groups'] if group['copy']}
                if missing := group_targets - page_targets:
                    raise ValueError(f"{slide['id']} small type refers to unknown page style targets: "
                                     + ', '.join(sorted(missing)))
    prepared_pages = []
    planned_slides = {slide['id']: slide for slide in plan['slides']} if plan_path else {}
    for i, row in enumerate(slides, 1):
        ident = row.get('id', f'slide-{i:02}')
        if not re.fullmatch('[a-z0-9][a-z0-9_-]*', ident):
            raise ValueError('Slide id must be a portable stable name')
        source = (base / row['svg']).resolve()
        svg = E.parse(source).getroot()
        validate_svg(svg, canvas)
        planned = planned_slides.get(ident, {})
        if style_targets and plan_path and poster_review_applies(plan, planned):
            reference = planned.get('reference_use', {})
            if not reference.get('pages') and reference.get('mode') != 'extend':
                raise ValueError(f'{ident} needs its own primary poster reference or an explicit extension')
            if not any(i in target['pages'] for target in style_targets.values()):
                raise ValueError(f'{ident} needs a visual style target for its own poster review')
        check_trial_fonts(svg, source.parent, trials, ident, planned.get('font_review', {}), slide_plan=planned)
        verify_svg_peers(svg, planned.get('type_peers'), i)
        prepared_pages.append((row, ident, source, svg))
    for d in ['project/svg_output','project/images','project/notes']:(out/d).mkdir(parents=True,exist_ok=True)
    save(out/'project/style-profile.json',profile)
    if plan_path:
        save(out/'project/plan.json',plan);write_documents(out/'project/plan.json')
        if archive_required:
            copy_content_history(plan_path.parent / REVIEW_HISTORY, out / REVIEW_HISTORY)
        if expansion:
            copy_pilot_history(expansion, out / REVIEW_HISTORY)
    pages=[];contracts={'schema':1,'pages':{}};sources=[]
    for i, (row, ident, source, svg) in enumerate(prepared_pages, 1):
        ids={e.get('id'):f'p{i}-'+e.get('id') for e in svg.iter() if e.get('id')}
        if len(ids)!=sum(bool(e.get('id')) for e in svg.iter()):raise ValueError('Duplicate source IDs')
        for el in svg.iter():
            for attr,val in list(el.attrib.items()):
                if attr=='id':el.set(attr,ids[val]);continue
                for old,new in ids.items():val=val.replace(f'url(#{old})',f'url(#{new})')
                if val.startswith('#') and val[1:] in ids:val='#'+ids[val[1:]]
                el.set(attr,val)
        parents={child:parent for parent in svg.iter() for child in parent}
        for image_index,image in enumerate(svg.iter(Q+'image'),1):
            href=image.get('href') or image.get('{http://www.w3.org/1999/xlink}href','')
            if re.match(r'^[a-z]+://|^data:',href,re.I):raise ValueError('Download/verify raster assets locally before authoring')
            asset=(source.parent/href).resolve()
            if asset.suffix.lower() not in ['.png','.jpg','.jpeg','.webp']:raise ValueError('Use local raster assets for SVG image elements')
            name=sha(asset)[:20]+asset.suffix.lower();dest=out/'project/images'/name
            if not dest.exists():shutil.copyfile(asset,dest)
            image.set('href','../images/'+name);image.attrib.pop('{http://www.w3.org/1999/xlink}href',None)
            owner=image
            while not owner.get('id') and owner in parents:owner=parents[owner]
            original_id=owner.get('id',f'p{i}-image-{image_index}').removeprefix(f'p{i}-')
            sources.append({'page':i,'slot':original_id,'file':name,'source':row.get('image_sources',{}).get(original_id,'User-provided asset; record the original source before delivery')})
        filename=f'{i:02}_{ident}.svg';(out/'project/svg_output'/filename).write_text(E.tostring(svg,encoding='unicode'),encoding='utf-8')
        (out/'project/notes'/(Path(filename).stem+'.md')).write_text(row.get('notes',''),encoding='utf-8')
        c=copy.deepcopy(row.get('contract',{'rules':[]}))
        for rule in c.get('rules',[])+c.get('allow_overlap',[]):
            rule['items']=[ids.get(x,x) for x in rule.get('items',[])]
            if 'owner' in rule:rule['owner']=ids.get(rule['owner'],rule['owner'])
            if 'offsets' in rule:rule['offsets']={ids.get(k,k):v for k,v in rule['offsets'].items()}
        contracts['pages'][str(i)]=c;pages.append({'page':i,'id':ident,'name':row.get('name',ident),'svg':'project/svg_output/'+filename})
    save(out/'project/layout-contracts.json',contracts);save(out/'project/image_sources.json',sources)
    w,h=canvas;title=spec.get('title','Presentation preview');language=profile.get('language','en-US');labels=['上一页','下一页','全部页面'] if language.lower().startswith('zh') else ['Previous','Next','All pages'];opts=''.join(f'<option value="{p["page"]}">{p["page"]} {html.escape(p["name"])}</option>' for p in pages)
    document='''<!doctype html><html lang="'''+html.escape(language)+'''"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'''+html.escape(title)+'''</title><style>
*{box-sizing:border-box}body{margin:0;background:#e5e7eb;font-family:Arial,sans-serif}.toolbar{display:flex;align-items:center;gap:12px;background:white;padding:12px 24px;position:sticky;top:0;z-index:2}.toolbar b{margin-right:auto}.toolbar button,.toolbar select{padding:8px}.pages{max-width:'''+str(w+56)+'''px;margin:22px auto;padding:0 28px}.page{width:100%;aspect-ratio:'''+str(w)+'/'+str(h)+''';background:white;margin-bottom:24px;overflow:hidden;line-height:0;box-shadow:0 3px 15px #0002}.page svg{width:100%;height:100%;display:block}.single .page{display:none}.single .page.selected{display:block}@media print{.toolbar{display:none}.pages{padding:0;margin:0}.page{display:block!important;page-break-after:always;box-shadow:none;margin:0}}@page{size:'''+str(w)+'px '+str(h)+'''px;margin:0}</style><body><nav class="toolbar"><b>'''+html.escape(title)+'''</b><button data-action="previous" onclick="step(-1)">'''+labels[0]+'''</button><select id="pageSelect" onchange="show(+this.value)">'''+opts+'''</select><button data-action="next" onclick="step(1)">'''+labels[1]+'''</button><button data-action="all" onclick="allPages()">'''+labels[2]+'''</button></nav><main class="pages"></main><script>
const pageCount='''+str(len(pages))+''';let current=1;function show(n){current=Math.min(pageCount,Math.max(1,n));document.body.classList.add('single');document.querySelectorAll('.page').forEach((p,i)=>p.classList.toggle('selected',i===current-1));document.querySelector('#pageSelect').value=current;window.scrollTo(0,0)}function step(d){show(current+d)}function allPages(){document.body.classList.remove('single')}document.addEventListener('keydown',e=>{if(e.key==='ArrowRight')step(1);if(e.key==='ArrowLeft')step(-1)});show(1);
</script></body></html>'''
    (out/'preview.html').write_text(document,encoding='utf-8')
    save(out/'delivery-scope.json',scope)
    build = {'schema':3,'title':title,'canvas':canvas,'pages':pages,'scope_sha256':sha(out/'delivery-scope.json'),'planning_required':bool(plan_path),'content_review_required':content_review_required,'font_trials_required':trials is not None,'planning_exemption':spec.get('planning_waiver')}
    if plan_path:
        build['photo_grounding_required'] = True
        try:
            build['photo_plan_base'] = os.path.relpath(plan_path.parent, out.resolve())
        except ValueError:  # The plan can be on a different Windows volume.
            build['photo_plan_base'] = str(plan_path.parent)
        if strict_reference:
            build['workflow_sha256'] = current_version()['sha256']
            build['reference_fidelity_sha256'] = plan['content_intake']['reference_study']['fidelity_receipt_sha256']
            proof = {'workflow_sha256': build['workflow_sha256'], 'fidelity_sha256': build['reference_fidelity_sha256'],
                     'plan_base': build['photo_plan_base']}
            if expansion:
                proof['expansion_sha256'] = expansion['id']
                proof['expansion_plan_sha256'] = expansion['version']['full_plan_sha256']
            save(out/'project/reference-fidelity.json', proof)
    if archive_required:
        build['review_archive_required'] = True
    if plan_path and any(poster_review_applies(plan, slide) for slide in plan['slides']):
        build['poster_review_protocol'] = POSTER_REVIEW_PROTOCOL
        build['poster_artwork_required'] = True
        build['poster_copy_checklist_required'] = True
        if poster_reference_ids(plan):
            build['poster_study_depth_required'] = True
            build['poster_lettering_required'] = True
    save(out/'build.json', build);refresh(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--spec',type=Path);g.add_argument('--refresh',action='store_true')
    a=p.parse_args();root=a.out.resolve()
    if a.refresh:refresh(root)
    else:initialize(a.spec.resolve(),root)
