import zipfile
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_定稿.docx'
z=zipfile.ZipFile(src)
doc=etree.fromstring(z.read('word/document.xml'))
allp=list(doc.iter(W+'p'))
def txt(p): return ''.join(t.text or '' for t in p.iter(W+'t'))
# dump all sectPr full xml
for i,p in enumerate(allp):
    pPr=p.find(W+'pPr')
    if pPr is not None:
        sp=pPr.find(W+'sectPr')
        if sp is not None:
            print('PARA',i,'sectPr:')
            print(etree.tostring(sp, pretty_print=True).decode()[:1500])
body=doc.find(W+'body')
sp=body.find(W+'sectPr')
print('BODY sectPr:')
print(etree.tostring(sp, pretty_print=True).decode()[:1500])
for part in ['word/footer1.xml','word/footer2.xml','word/header1.xml','word/header2.xml']:
    x=etree.fromstring(z.read(part))
    print(part, 'text:', repr(''.join(t.text or '' for t in x.iter(W+'t'))), '| PAGE field:', b'PAGE' in z.read(part))
