import sys, hashlib, re, json
sys.path.insert(0, '/home/hatch/workspace/tools/paper-format-agent/.venv/lib/python3.12/site-packages')
from docx import Document
from paper_format_agent.quality import build_content_fingerprint, normalize_for_content_guard
from lxml import etree
import zipfile
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

def pfa_fp(path):
    return build_content_fingerprint(Document(path))

def pfa_fp_notoc(path):
    """PFA fingerprint with TOC entry page numbers normalized away."""
    doc = Document(path)
    parts=[]
    for p in doc.paragraphs:
        if p.text:
            t=p.text
            t=re.sub(r'\s*\d+\s*$','',t) if re.match(r'^(摘　要|第.+章|附　录|附录 [A-G]|[一二三四五六七八九十]+、)', t) and len(parts)>=0 and False else t
            parts.append(normalize_for_content_guard(t))
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                if cell.text:
                    parts.append(normalize_for_content_guard(cell.text))
    return hashlib.sha256("\n".join(parts).encode('utf-8',errors='ignore')).hexdigest()

def full_dump(path):
    z=zipfile.ZipFile(path)
    doc=etree.fromstring(z.read('word/document.xml'))
    out=[]
    for p in doc.iter(W+'p'):
        out.append(''.join(t.text or '' for t in p.iter(W+'t')))
    return out

if __name__=='__main__':
    path=sys.argv[1]; mode=sys.argv[2]
    if mode=='pfa':
        print(json.dumps({'pfa_raw': pfa_fp(path)}))
    elif mode=='dump':
        d=full_dump(path)
        with open(sys.argv[3],'w',encoding='utf-8') as f:
            for i,line in enumerate(d): f.write(f'{i}\t{line}\n')
        print('paras:', len(d))
