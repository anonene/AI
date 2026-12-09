import zipfile, re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
allp=list(doc.iter(W+'p'))
def clean(x):
    s=etree.tostring(x).decode()
    s=re.sub(r'xmlns:[a-z0-9]+="[^"]*"','',s)
    return s
for idx in (24,26,99,104):
    p=allp[idx]
    print('=== para',idx)
    print(clean(p)[:1600])
    print()
