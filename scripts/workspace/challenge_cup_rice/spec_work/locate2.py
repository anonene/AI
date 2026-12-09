import subprocess, re, sys, json, zipfile
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
pdf=sys.argv[1]
out=subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout
pages=out.split('\f')
if pages and not pages[-1].strip(): pages=pages[:-1]
print('physical pages:', len(pages))
def footer_num(pg):
    lines=[l.strip() for l in pg.splitlines() if l.strip()]
    for l in reversed(lines[-4:]):
        m=re.match(r'^—\s*(.+?)\s*—$', l)
        if m: return m.group(1)
    return None
footers=[footer_num(pg) for pg in pages]
def norm(s): return re.sub(r'\s+','',s.replace('　',''))
HEADER=norm('“农育丰植”全自动水稻秧盘育苗装置项目计划书')
def content_lines(pg):
    ls=[norm(l) for l in pg.splitlines() if l.strip()]
    if ls and ls[0]==HEADER: ls=ls[1:]
    return ls
page_lines=[ [norm(l) for l in pg.splitlines()] for pg in pages]
page_first=[ (content_lines(pg)[0] if content_lines(pg) else '') for pg in pages]
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_规范版.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
sty=etree.fromstring(z.read('word/styles.xml'))
smap={}
for s in sty.iter(W+'style'):
    nm=s.find(W+'name'); smap[s.get(W+'styleId')]= nm.get(W+'val') if nm is not None else '?'
allp=list(doc.iter(W+'p'))
def txt(p): return ''.join(t.text or '' for t in p.iter(W+'t'))
def styof(p):
    pPr=p.find(W+'pPr')
    if pPr is not None:
        ps=pPr.find(W+'pStyle')
        if ps is not None: return smap.get(ps.get(W+'val'), ps.get(W+'val'))
    return None
heads=[]
for i,p in enumerate(allp):
    s=styof(p)
    if s in ('heading 1','heading 2'): heads.append((i,s,txt(p).strip()))
APP={1020,1027,1068,1072,1081,1097,1169}
results=[]; start=3
for pi,s,t in heads:
    nt=norm(t); need_top = (s=='heading 1') or (pi in APP)
    found=None
    for k in range(start, len(pages)):
        if need_top:
            if page_first[k]==nt: found=k; break
        else:
            if any(ln.startswith(nt) for ln in page_lines[k]): found=k; break
    if found is None:
        print('NOT FOUND:', pi, t, 'need_top=',need_top); results.append((pi,s,t,None,None))
    else:
        results.append((pi,s,t,found+1,footers[found])); start=found
    print(f'{pi:5d} {s:9s} phys={found+1 if found is not None else "?"} printed={footers[found] if found is not None else "?"} | {t[:38]}')
json.dump([{'para':pi,'style':s,'title':t,'phys':phys,'printed':ft} for pi,s,t,phys,ft in results], open('headings3.json','w'), ensure_ascii=False)
json.dump(footers, open('footers3.json','w'))
print('total pages:', len(pages))
