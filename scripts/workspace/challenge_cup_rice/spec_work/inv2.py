import zipfile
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
def pinfo(p):
    pPr=p.find(W+'pPr')
    sid=None
    if pPr is not None:
        ps=pPr.find(W+'pStyle')
        if ps is not None: sid=ps.get(W+'val')
    txt=''.join(t.text or '' for t in p.iter(W+'t'))
    return smap.get(sid,sid), txt
print('=== HEADINGS ===')
for i,p in enumerate(allp):
    s,t=pinfo(p)
    if s and 'heading' in str(s):
        print(i, s, '|', t[:80])
