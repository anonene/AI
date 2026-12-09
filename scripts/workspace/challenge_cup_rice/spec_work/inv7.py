import zipfile
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
styles=etree.fromstring(z.read('word/styles.xml'))
smap={}
for s in styles.iter(W+'style'):
    nm=s.find(W+'name'); smap[s.get(W+'styleId')]= nm.get(W+'val') if nm is not None else '?'
allp=list(doc.iter(W+'p'))
def txt(p): return ''.join(t.text or '' for t in p.iter(W+'t'))
def sty(p):
    pPr=p.find(W+'pPr')
    if pPr is not None:
        ps=pPr.find(W+'pStyle')
        if ps is not None: return smap.get(ps.get(W+'val'), ps.get(W+'val'))
    return '-'
def runsizes(p):
    out=[]
    for r in p.findall(W+'r'):
        rPr=r.find(W+'rPr'); sz=None; b=False; fn=None
        if rPr is not None:
            s=rPr.find(W+'sz');  sz=s.get(W+'val') if s is not None else None
            b=rPr.find(W+'b') is not None
            rf=rPr.find(W+'rFonts'); fn=rf.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia') if rf is not None else None
        t=''.join(x.text or '' for x in r.iter(W+'t'))
        if t.strip(): out.append((sz,b,fn,t[:18]))
    return out
# chapter 3 section 1 area 161..215
for i in range(159,216):
    p=allp[i]
    print(i, sty(p), runsizes(p)[:3], '|', txt(p)[:50])
