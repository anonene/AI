import subprocess, re, sys, json, zipfile
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
pdf=sys.argv[1]
out=subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout
pages=out.split('\f')
if pages and not pages[-1].strip(): pages=pages[:-1]
def footer_num(pg):
    lines=[l.strip() for l in pg.splitlines() if l.strip()]
    for l in reversed(lines[-4:]):
        m=re.match(r'^—\s*(.+?)\s*—$', l)
        if m: return m.group(1)
    return None
footers=[footer_num(pg) for pg in pages]
def norm(s): return re.sub(r'\s+','',s.replace('　',''))
page_lines=[[norm(l) for l in pg.splitlines()] for pg in pages]
# headings from docx (current output file = pass1 state; titles unchanged from original)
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
    if s in ('heading 1','heading 2'):
        heads.append((i,s,txt(p).strip()))
print('headings:', len(heads))
results=[]
start_page=3  # 0-based phys index 3 = abstract page (phys 4)
for idx,(pi,s,t) in enumerate(heads):
    nt=norm(t)
    found=None
    for pi2 in range(start_page, len(pages)):
        for ln in page_lines[pi2]:
            if ln.startswith(nt):
                found=pi2; break
        if found is not None: break
    if found is None:
        results.append((pi,s,t,None,None)); print('NOT FOUND:', pi, t)
    else:
        results.append((pi,s,t,found+1,footers[found]))
        start_page=found  # monotonic: next heading search starts at same page
for pi,s,t,phys,ft in results:
    print(f'{pi:5d} {s:9s} phys={phys} printed={ft} | {t[:40]}')
json.dump([{'para':pi,'style':s,'title':t,'phys':phys,'printed':ft} for pi,s,t,phys,ft in results], open('headings1.json','w'), ensure_ascii=False)
json.dump(footers, open('footers1.json','w'))
