import zipfile, re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
styles=etree.fromstring(z.read('word/styles.xml'))
smap={}
for s in styles.iter(W+'style'):
    nm=s.find(W+'name')
    smap[s.get(W+'styleId')]= nm.get(W+'val') if nm is not None else '?'
allp=list(doc.iter(W+'p'))
def txt(p): return ''.join(t.text or '' for t in p.iter(W+'t'))
def sty(p):
    pPr=p.find(W+'pPr')
    if pPr is not None:
        ps=pPr.find(W+'pStyle')
        if ps is not None: return smap.get(ps.get(W+'val'), ps.get(W+'val'))
    return None
print('=== FRONT 0..115 ===')
for i in range(0,116):
    p=allp[i]
    pPr=p.find(W+'pPr')
    sect = pPr is not None and pPr.find(W+'sectPr') is not None
    print(i, sty(p), '|', txt(p)[:75], '<<SECT>>' if sect else '')
