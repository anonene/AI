import zipfile
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
allp=list(doc.iter(W+'p'))
# TOC paragraph 25 detailed
for idx in (24,25,26,99):
    print('--- para',idx)
    print(etree.tostring(allp[idx]).decode()[:1200])
