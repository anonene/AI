import zipfile, json, re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
F='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_规范版.docx'
heads=json.load(open('headings2.json'))
assert len(heads)==82
z=zipfile.ZipFile(F)
doc=etree.fromstring(z.read('word/document.xml'))
allp=list(doc.iter(W+'p'))
def txt(p): return ''.join(t.text or '' for t in p.iter(W+'t'))
def norm(s): return re.sub(r'\s+','',s.replace('　',''))
toc_paras=allp[24:106]
assert len(toc_paras)==82
for k,(tp,h) in enumerate(zip(toc_paras,heads)):
    t=txt(tp)
    m=re.match(r'^(.*?)(\d+)\s*$', t)
    assert m, (k,t)
    title_part=m.group(1)
    assert norm(title_part)==norm(h['title']), (k, title_part, h['title'])
    # last run holds the number
    runs=[r for r in tp.iter(W+'r')]
    lastr=runs[-1]
    lt=''.join(x.text or '' for x in lastr.iter(W+'t'))
    assert lt.strip()==m.group(2), (k, lt, m.group(2))
    for x in lastr.iter(W+'t'): x.text=''
    lastr.iter(W+'t').__next__().text = str(h['printed'])
    print(k, title_part.strip()[:26], m.group(2), '->', h['printed'])
newdoc=etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
parts=[(item, z.read(item.filename)) for item in z.infolist()]; z.close()
with zipfile.ZipFile(F,'w',zipfile.ZIP_DEFLATED) as zo:
    for item,data in parts:
        if item.filename=='word/document.xml': data=newdoc
        zo.writestr(item, data)
print('TOC updated in place')
