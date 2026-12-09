import zipfile, re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
allp=list(doc.iter(W+'p'))
def txt(p): return ''.join(t.text or '' for t in p.iter(W+'t'))
def allbold(p):
    rs=p.findall(W+'r')
    if not rs: return False
    for r in rs:
        t=''.join(x.text or '' for x in r.iter(W+'t'))
        if not t.strip(): continue
        rPr=r.find(W+'rPr')
        b = rPr is not None and rPr.find(W+'b') is not None and (rPr.find(W+'b').get(W+'val') not in ('0','false'))
        if not b: return False
    return True
# candidate L3: short bold paragraphs in body (after 114) that look like subheadings
pat=re.compile(r'^(\d+\.\d+\.\d+|[（(]\d+[）)]|\d+[、.．])')
cnt=0
for i,p in enumerate(allp):
    if i<114: continue
    t=txt(p).strip()
    if t and len(t)<=45 and allbold(p):
        print(i,'BOLD|',t[:60]); cnt+=1
print('bold short paras:',cnt)
