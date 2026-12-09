import zipfile, re, copy, shutil
from lxml import etree

W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
SRC='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
OUT='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_规范版.docx'
SONG='宋体'; HEI='黑体'; TNR='Times New Roman'

z=zipfile.ZipFile(SRC)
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
def intable(p):
    a=p.getparent()
    while a is not None:
        if a.tag==W+'tbl': return True
        a=a.getparent()
    return False

PPR_ORDER=['pStyle','keepNext','keepLines','pageBreakBefore','framePr','widowControl','numPr',
 'suppressLineNumbers','pBdr','shd','tabs','suppressAutoHyphens','kinsoku','wordWrap','overflowPunct',
 'topLinePunct','autoSpaceDE','autoSpaceDN','bidi','adjustRightInd','snapToGrid','spacing','ind',
 'contextualSpacing','mirrorIndents','suppressOverlap','jc','textDirection','textAlignment',
 'textboxTightWrap','outlineLvl','divId','cnfStyle','rPr','sectPr','pPrChange']
RPR_ORDER=['rStyle','rFonts','b','bCs','i','iCs','caps','smallCaps','strike','dstrike','outline',
 'shadow','emboss','imprint','noProof','snapToGrid','vanish','webHidden','color','spacing','w','kern',
 'position','sz','szCs','highlight','u','effect','bdr','shd','fitText','vertAlign','rtl','cs','em',
 'lang','eastAsianLayout','specVanish','oMath','rPrChange']
def ordered_insert(parent, elem, order):
    tag=etree.QName(elem).localname
    idx=order.index(tag)
    for child in parent:
        ct=etree.QName(child).localname
        if ct in order and order.index(ct)>idx:
            child.addprevious(elem); return
    parent.append(elem)
def get_pPr(p):
    pPr=p.find(W+'pPr')
    if pPr is None:
        pPr=etree.Element(W+'pPr'); p.insert(0,pPr)
    return pPr
def get_rPr(r):
    rPr=r.find(W+'rPr')
    if rPr is None:
        rPr=etree.Element(W+'rPr'); r.insert(0,rPr)
    return rPr
def set_child(parent, tag, order, attrs):
    el=parent.find(W+tag)
    if el is None:
        el=etree.Element(W+tag); ordered_insert(parent, el, order)
    for k,v in attrs.items(): el.set(W+k, v)
    return el
def set_run_font(r, ascii_f, ea_f, sz):
    rPr=get_rPr(r)
    rf=rPr.find(W+'rFonts')
    if rf is None:
        rf=etree.Element(W+'rFonts'); ordered_insert(rPr, rf, RPR_ORDER)
    for a in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
        if rf.get(W+a) is not None: del rf.attrib[W+a]
    rf.set(W+'ascii', ascii_f); rf.set(W+'hAnsi', ascii_f); rf.set(W+'eastAsia', ea_f); rf.set(W+'cs', ascii_f)
    set_child(rPr,'sz',RPR_ORDER,{'val':str(sz)})
    set_child(rPr,'szCs',RPR_ORDER,{'val':str(sz)})
def set_para_align_ind(p, jc_val):
    pPr=get_pPr(p)
    set_child(pPr,'jc',PPR_ORDER,{'val':jc_val})
    ind=pPr.find(W+'ind')
    if ind is None:
        ind=etree.Element(W+'ind'); ordered_insert(pPr, ind, PPR_ORDER)
    ind.set(W+'firstLine','0'); ind.set(W+'left','0')
    if ind.get(W+'firstLineChars') is not None: del ind.attrib[W+'firstLineChars']
def add_pagebreak_before(p):
    pPr=get_pPr(p)
    if pPr.find(W+'pageBreakBefore') is None:
        ordered_insert(pPr, etree.Element(W+'pageBreakBefore'), PPR_ORDER)

log=[]
# ---------- A. sections ----------
# A1: para22 sectPr add pgNumType lowerRoman (before cols)
p22=allp[22]; sp22=p22.find(W+'pPr').find(W+'sectPr')
assert sp22 is not None
if sp22.find(W+'pgNumType') is None:
    pn=etree.Element(W+'pgNumType'); pn.set(W+'fmt','lowerRoman')
    cols=sp22.find(W+'cols'); cols.addprevious(pn)
    log.append('section1(cover) pgNumType=lowerRoman added')
# A2: clone sectPr from para106 into para113 (abstract end), drop start
sp106=allp[106].find(W+'pPr').find(W+'sectPr')
new_sp=copy.deepcopy(sp106)
pn=new_sp.find(W+'pgNumType')
assert pn is not None and pn.get(W+'fmt')=='lowerRoman'
if pn.get(W+'start') is not None: del pn.attrib[W+'start']
p113=allp[113]
assert '关键词' in txt(p113), txt(p113)[:30]
pPr113=get_pPr(p113)
assert pPr113.find(W+'sectPr') is None
pPr113.append(new_sp)
log.append('new section break after abstract (para113): header1/footer1 refs, lowerRoman continue')

# ---------- B. pageBreakBefore ----------
H1=[i for i,p in enumerate(allp) if styof(p)=='heading 1']
H2=[i for i,p in enumerate(allp) if styof(p)=='heading 2']
APP_H2=[1020,1027,1068,1072,1081,1097,1169]
for i in H1:
    if i in (107,114): continue  # follow section breaks
    add_pagebreak_before(allp[i])
for i in APP_H2:
    add_pagebreak_before(allp[i])
log.append(f'pageBreakBefore added to H1 chapters+appendix (except 107/114) and appendix A-G: {len(H1)-2+len(APP_H2)} paras')

# ---------- C. headings ----------
for i in H1:
    p=allp[i]; set_para_align_ind(p,'center')
    for r in p.iter(W+'r'): set_run_font(r, SONG, SONG, 32)
for i in H2:
    p=allp[i]; set_para_align_ind(p,'left')
    for r in p.iter(W+'r'): set_run_font(r, SONG, SONG, 30)
log.append(f'H1 formatted: {len(H1)} paras (Songti 16pt center); H2 formatted: {len(H2)} paras (Songti 15pt left)')

# ---------- D/E. body + captions ----------
cap_re=re.compile(r'^[图表]\s*[A-Z0-9]+[-－]')
nbody=0; ncap=0; nother=0
for i,p in enumerate(allp):
    if i<107 or intable(p): continue
    s=styof(p)
    if s and 'heading' in str(s): continue
    t=txt(p).strip()
    if cap_re.match(t) and len(t)<60:
        for r in p.iter(W+'r'): set_run_font(r, SONG, SONG, 18)
        ncap+=1
    else:
        for r in p.iter(W+'r'): set_run_font(r, TNR, SONG, 24)
        nbody+=1
log.append(f'body paras set 12pt: {nbody}; caption paras set 9pt Songti: {ncap}')
assert ncap==88, ncap

# ---------- F. styles.xml heading styles + char styles ----------
def fix_style(style_el, sz, jc_val=None):
    rPr=style_el.find(W+'rPr')
    if rPr is not None:
        rf=rPr.find(W+'rFonts')
        if rf is not None:
            for a in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
                if rf.get(W+a) is not None: del rf.attrib[W+a]
            rf.set(W+'ascii',SONG); rf.set(W+'hAnsi',SONG); rf.set(W+'eastAsia',SONG); rf.set(W+'cs',SONG)
        for tag in ('sz','szCs'):
            e=rPr.find(W+tag)
            if e is not None: e.set(W+'val',str(sz))
        col=rPr.find(W+'color')
        if col is not None:
            col.set(W+'val','000000')
            for a in ('themeColor','themeShade','themeTint'):
                if col.get(W+a) is not None: del col.attrib[W+a]
    if jc_val:
        pPr=style_el.find(W+'pPr')
        if pPr is not None:
            jc=pPr.find(W+'jc')
            if jc is None:
                jc=etree.Element(W+'jc'); pPr.append(jc)
            jc.set(W+'val',jc_val)
            ind=pPr.find(W+'ind')
            if ind is not None: ind.set(W+'firstLine','0')
for s in sty.iter(W+'style'):
    nm=s.find(W+'name'); name=nm.get(W+'val') if nm is not None else ''
    if name=='heading 1': fix_style(s,32,'center')
    elif name=='heading 2': fix_style(s,30,'left')
    elif name=='heading 3': fix_style(s,28,'left')
    elif name in ('Heading 1 Char','Heading 2 Char','Heading 3 Char'):
        fix_style(s, {'Heading 1 Char':32,'Heading 2 Char':30,'Heading 3 Char':28}[name])
log.append('styles.xml: Heading1/2/3 + Char styles normalized to Songti 32/30/28 black')

# ---------- write out ----------
newdoc=etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
newsty=etree.tostring(sty, xml_declaration=True, encoding='UTF-8', standalone=True)
zin=zipfile.ZipFile(SRC)
with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED) as zo:
    for item in zin.infolist():
        data=zin.read(item.filename)
        if item.filename=='word/document.xml': data=newdoc
        elif item.filename=='word/styles.xml': data=newsty
        zo.writestr(item, data)
print('\n'.join(log))
print('written:', OUT)
