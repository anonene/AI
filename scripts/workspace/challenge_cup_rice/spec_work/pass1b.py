import zipfile
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
F='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_规范版.docx'
z=zipfile.ZipFile(F)
doc=etree.fromstring(z.read('word/document.xml'))
sty=etree.fromstring(z.read('word/styles.xml'))
smap={}
for s in sty.iter(W+'style'):
    nm=s.find(W+'name'); smap[s.get(W+'styleId')]= nm.get(W+'val') if nm is not None else '?'
allp=list(doc.iter(W+'p'))
def styof(p):
    pPr=p.find(W+'pPr')
    if pPr is not None:
        ps=pPr.find(W+'pStyle')
        if ps is not None: return smap.get(ps.get(W+'val'), ps.get(W+'val'))
    return None
def txt(p): return ''.join(t.text or '' for t in p.iter(W+'t'))
PPR_ORDER=['pStyle','keepNext','keepLines','pageBreakBefore','framePr','widowControl','numPr',
 'suppressLineNumbers','pBdr','shd','tabs','suppressAutoHyphens','kinsoku','wordWrap','overflowPunct',
 'topLinePunct','autoSpaceDE','autoSpaceDN','bidi','adjustRightInd','snapToGrid','spacing','ind',
 'contextualSpacing','mirrorIndents','suppressOverlap','jc','textDirection','textAlignment',
 'textboxTightWrap','outlineLvl','divId','cnfStyle','rPr','sectPr','pPrChange']
def ordered_insert(parent, elem, order):
    tag=etree.QName(elem).localname; idx=order.index(tag)
    for child in parent:
        ct=etree.QName(child).localname
        if ct in order and order.index(ct)>idx:
            child.addprevious(elem); return
    parent.append(elem)
H1=[i for i,p in enumerate(allp) if styof(p)=='heading 1']
APP_H2=[1020,1027,1068,1072,1081,1097,1169]
targets=[i for i in H1 if i not in (107,114)]+APP_H2
for i in targets:
    p=allp[i]; pPr=p.find(W+'pPr')
    el=pPr.find(W+'pageBreakBefore')
    before = 'absent' if el is None else f'val={el.get(W+"val")}'
    if el is None:
        ordered_insert(pPr, etree.Element(W+'pageBreakBefore'), PPR_ORDER); after='added bare (true)'
    else:
        if el.get(W+'val') is not None: del el.attrib[W+'val']
        after='val removed (true)'
    print(i, styof(p), '|', txt(p)[:24], '|', before, '->', after)
newdoc=etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
parts=[(item, z.read(item.filename)) for item in z.infolist()]
z.close()
with zipfile.ZipFile(F,'w',zipfile.ZIP_DEFLATED) as zo:
    for item, data in parts:
        if item.filename=='word/document.xml': data=newdoc
        zo.writestr(item, data)
print('rewritten in place')
