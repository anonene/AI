#!/usr/bin/env python3
"""Export the already-reviewed HTML/SVG build through official ppt-master."""
import argparse,hashlib,json,os,subprocess,sys
from pathlib import Path
from uuid import uuid4
from verify_pptx import verify, verify_authored_content
from review_gate import require
from plan_project import verify_build
from east_asian_fonts import preserve_fonts, requested_fonts
from native_data_review import native_requirements
from type_peers import published_peer_pages
from ppt_master_runtime import inspect_ppt_master, resolve_ppt_master
SKILL=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',required=True,type=Path,help='Directory produced by build_html.py')
    ap.add_argument('--ppt-master',type=Path,help='Path to a complete PPT Master skill directory (6.9.0 or later)')
    ap.add_argument('--pptx',type=Path,help='Defaults to OUT/template.pptx')
    ap.add_argument('--native-charts-and-tables', action='store_true',
                    help='Opt into native readback for all active PPT Master chart and table markers')
    ap.add_argument('--allow-different-version',action='store_true',help=argparse.SUPPRESS)
    a=ap.parse_args();root=a.out.resolve()
    verify_build(root,final=True)
    prior=root/'export-manifest.json'
    if prior.exists():
        last=json.loads(prior.read_text(encoding='utf-8'));p=Path(last['pptx'])
        if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest()!=last['pptx_sha256']:
            raise ValueError('The last PPTX was edited outside this project. Adopt that PPTX through the native edit route before exporting; do not replace manual edits from stale SVGs.')
    try:
        master=resolve_ppt_master(a.ppt_master)
        master_version=inspect_ppt_master(master)
    except (OSError, RuntimeError) as error:
        ap.exit(1, f'{error}\n')
    m=json.loads((root/'build.json').read_text(encoding='utf-8'))
    for item in m['files']:
        if hashlib.sha256((root/item['path']).read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Source changed after HTML build: '+item['path'])
    report_file=root/'preview-report.json'
    if not report_file.is_file():raise ValueError('First render and inspect HTML using render_check.cjs')
    report=json.loads(report_file.read_text(encoding='utf-8'))
    if report.get('status')!='passed' or report.get('build_digest')!=m['build_digest']:raise ValueError('HTML check failed or is stale; rebuild/check before PPT export')
    require(root,'html')
    font_selections = requested_fonts(root, m['pages'])
    native = native_requirements(root, m, explicit=a.native_charts_and_tables)
    dest=(a.pptx or root/'template.pptx').resolve();dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():raise FileExistsError('Use a new PPTX filename for a revision; do not overwrite an open or unrelated presentation.')
    checked_objects = font_selections or native or any(published_peer_pages(root).values())
    export_path = dest.with_name(f'.{dest.stem}-export-{uuid4().hex}.pptx') if checked_objects else dest
    project=root/'project'
    env=os.environ.copy();env['PYTHONUTF8']='1'
    def run(script,*args):subprocess.run([sys.executable,str(SKILL/'scripts/keep_temp_runner.py'),str(master/'scripts'/script),*map(str,args)],check=True,env=env)
    run('attribution_guard.py')
    run('svg_quality_checker.py',project,'--quick-generate','--canonical-authoring','--stage','final','--json')
    native_args = ('--native-charts-and-tables',) if native else ()
    run('svg_to_pptx.py',project,'--quick-generate','--with-notes','--no-animations','--primary-language',json.loads((root/'project/style-profile.json').read_text(encoding='utf-8')).get('language','en-US'),*native_args,'-o',export_path)
    preserve_fonts(export_path, font_selections)
    result=verify(export_path,len(m['pages']),m['canvas'],native_requirements=native)
    if font_selections:result['east_asian_fonts']=font_selections
    if result['status']=='passed':
        try:
            verify_authored_content(root, m, result, pptx=export_path)
        except ValueError as error:
            result.update(status='failed', authored_content_error=str(error))
    (root/'pptx-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    if result['status']!='passed':raise ValueError(result.get('authored_content_error', 'PPTX package verification failed'))
    if export_path != dest:
        if dest.exists():raise FileExistsError(f'Output appeared during conversion: {dest}')
        export_path.rename(dest)
    manifest = {'schema':1,'build_digest':m['build_digest'],'pptx':str(dest),'pptx_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'pages':result['pages'],'ppt_master_version':master_version}
    if native:
        manifest['native_data'] = result['native_data']
    (root/'export-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'pptx':str(dest),'pages':result['slides'],'status':'passed','next':'Render/read back the PPTX and compare with the HTML screenshots.'},ensure_ascii=False))

if __name__=='__main__':main()
