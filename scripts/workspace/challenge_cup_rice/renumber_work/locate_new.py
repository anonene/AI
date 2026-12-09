import subprocess, re, sys, json, zipfile
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
pdf=sys.argv[1]; docx=sys.argv[2]; outjson=sys.argv[3]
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
z=zipfile.ZipFile(docx)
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
print('headings:', len(heads), '| pdf pages:', len(pages))
results=[]; start=3
for pi,s,t in heads:
    nt=norm(t); found=None
    for pi2 in range(start, len(pages)):
        for ln in page_lines[pi2]:
            if ln==nt:   # exact standalone line = body heading (TOC lines carry trailing page num)
                found=pi2; break
        if found is not None: break
    if found is None:
        results.append({'para':pi,'style':s,'title':t,'phys':None,'printed':None})
        print('NOT FOUND:', pi, t)
    else:
        results.append({'para':pi,'style':s,'title':t,'phys':found+1,'printed':footers[found]})
        start=found
json.dump({'results':results,'footers':footers,'pages':len(pages)}, open(outjson,'w'), ensure_ascii=False, indent=1)
chap=[r for r in results if r['style']=='heading 1']
for r in results:
    if r['style']=='heading 1': print('H1 phys', r['phys'], 'printed', r['printed'], '|', r['title'])
print('missing:', sum(1 for r in results if r['phys'] is None))
