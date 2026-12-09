import zipfile, re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
allp=list(doc.iter(W+'p'))
def txt(p): return ''.join(t.text or '' for t in p.iter(W+'t'))
def intable(p):
    a=p.getparent()
    while a is not None:
        if a.tag==W+'tbl': return True
        a=a.getparent()
    return False
def runinfo(p):
    out=[]
    for r in p.findall(W+'r'):
        rPr=r.find(W+'rPr'); sz=None;b=False;ea=None;col=None
        if rPr is not None:
            s=rPr.find(W+'sz'); sz=s.get(W+'val') if s is not None else None
            b=rPr.find(W+'b') is not None
            rf=rPr.find(W+'rFonts'); ea=rf.get(W+'eastAsia') if rf is not None else None
            c=rPr.find(W+'color'); col=c.get(W+'val') if c is not None else None
        t=''.join(x.text or '' for x in r.iter(W+'t'))
        if t.strip(): out.append((sz,b,ea,col))
    return out
cap=re.compile(r'^[图表]\s*[A-Z0-9]+[-－]')
print('=== CAPTIONS (non-table) ===')
for i,p in enumerate(allp):
    t=txt(p).strip()
    if cap.match(t) and not intable(p):
        print(i, runinfo(p)[:2], '|', t[:55])
print('=== TOC title para 23 ===')
print(23, runinfo(allp[23]), '|', txt(allp[23]))
print('=== cover title paras ===')
for i in (3,4,7,9):
    print(i, runinfo(allp[i])[:2], '|', txt(allp[i])[:30])
