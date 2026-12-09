import zipfile, re, sys
from lxml import etree
sys.path.insert(0, '/home/hatch/workspace/tools/paper-format-agent/.venv/lib/python3.12/site-packages')
from docx import Document
from paper_format_agent.quality import build_content_fingerprint
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def normalized_variant(src, dst):
    z=zipfile.ZipFile(src)
    doc=etree.fromstring(z.read('word/document.xml'))
    allp=list(doc.iter(W+'p'))
    for p in allp[24:106]:
        runs=[r for r in p.iter(W+'r')]
        if runs:
            for x in runs[-1].iter(W+'t'): x.text=''
    data=etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    parts=[(it, z.read(it.filename)) for it in z.infolist()]; z.close()
    with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as zo:
        for it,d in parts:
            zo.writestr(it, data if it.filename=='word/document.xml' else d)
normalized_variant('before_copy.docx','before_norm.docx')
normalized_variant('/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_规范版.docx','after_norm.docx')
print('PFA raw before     :', build_content_fingerprint(Document('before_copy.docx')))
print('PFA raw after      :', build_content_fingerprint(Document('/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_规范版.docx')))
print('PFA TOC-norm before:', build_content_fingerprint(Document('before_norm.docx')))
print('PFA TOC-norm after :', build_content_fingerprint(Document('after_norm.docx')))
