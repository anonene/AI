import zipfile, re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
rels=etree.fromstring(z.read('word/_rels/document.xml.rels'))
R='{http://schemas.openxmlformats.org/package/2006/relationships}'
for r in rels.iter(R+'Relationship'):
    if 'header' in r.get('Type') or 'footer' in r.get('Type'):
        print(r.get('Id'), r.get('Target'))
# full pgNumType of each sectPr
allp=list(doc.iter(W+'p'))
for i,p in enumerate(allp):
    pPr=p.find(W+'pPr')
    if pPr is not None:
        sp=pPr.find(W+'sectPr')
        if sp is not None:
            pn=sp.find(W+'pgNumType'); tp=sp.find(W+'type'); tr=sp.find(W+'titlePg')
            print('para',i,'pgNumType:', etree.tostring(pn).decode().strip() if pn is not None else None, '| type:', etree.tostring(tp).decode().strip() if tp is not None else None, '| titlePg:', tr is not None)
body=doc.find(W+'body'); sp=body.find(W+'sectPr')
pn=sp.find(W+'pgNumType'); tp=sp.find(W+'type')
print('BODY pgNumType:', etree.tostring(pn).decode().strip() if pn is not None else None, '| type:', etree.tostring(tp).decode().strip() if tp is not None else None)
