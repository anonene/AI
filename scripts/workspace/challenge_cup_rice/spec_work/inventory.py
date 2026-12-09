import zipfile, re, json
from lxml import etree
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
styles=etree.fromstring(z.read('word/styles.xml'))
# style id -> name map
smap={}
for s in styles.iter(W+'style'):
    nm=s.find(W+'name')
    smap[s.get(W+'styleId')]= nm.get(W+'val') if nm is not None else '?'
paras=doc.iter(W+'p')
rows=[]
for i,p in enumerate(doc.iter(W+'p')):
    pPr=p.find(W+'pPr')
    sid=None; 
    if pPr is not None:
        ps=pPr.find(W+'pStyle')
        if ps is not None: sid=ps.get(W+'val')
    txt=''.join(t.text or '' for t in p.iter(W+'t'))
    has_sect = pPr is not None and pPr.find(W+'sectPr') is not None
    has_img = p.find('.//'+W+'blip') is not None or p.find('.//{http://schemas.openxmlformats.org/drawingml/2006/picture}blip') is not None
    rows.append((i, smap.get(sid,sid), txt[:70], has_sect, has_img))
print('total w:p =', len(rows))
from collections import Counter
print('style counts:', Counter(r[1] for r in rows).most_common(20))
print('sectPr in paras:', [r[0] for r in rows if r[3]])
# body-level sectPr
body=doc.find(W+'body')
bsect=body.find(W+'sectPr')
print('body sectPr exists:', bsect is not None)
# headings
for i,s,t,hs,hi in rows:
    if s and ('Heading' in str(s) or '标题' in str(s)):
        print(i, s, '|', t)
