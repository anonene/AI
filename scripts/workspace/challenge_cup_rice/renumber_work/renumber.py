import re, json
from docx import Document

SRC = '/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_规范版.docx'
OUT = '/home/hatch/workspace/challenge_cup_rice/农育丰植_项目计划书_合并版_编号版.docx'

CN = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}
def cn2int(s):
    if s == '十': return 10
    if s.startswith('十'): return 10 + CN[s[1]]
    if s.endswith('十'): return CN[s[0]] * 10
    if '十' in s:
        a,b = s.split('十'); return CN[a]*10 + CN[b]
    return CN[s]

d = Document(SRC)

# safety: no heading styles inside tables
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                assert not p.style.name.startswith('Heading'), ('heading in table', p.text)

chap_re = re.compile(r'^第([一二三四五六七八九十]+)章')
sec_re  = re.compile(r'^([一二三四五六七八九十]+)、(.*)$', re.S)

mapping = []          # renumber records
headings = []         # ordered (old_text, new_text) for ALL H1/H2
chapter = None
k = 0
in_appendix = False
for i, p in enumerate(d.paragraphs):
    st = p.style.name
    if st == 'Heading 1':
        t = p.text
        m = chap_re.match(t)
        if m:
            chapter = cn2int(m.group(1)); k = 0; in_appendix = False
        elif t.startswith('附'):
            in_appendix = True; chapter = None
        headings.append({'para': i, 'old': t, 'new': t})
    elif st == 'Heading 2':
        t = p.text
        if in_appendix or chapter is None:
            headings.append({'para': i, 'old': t, 'new': t, 'note': 'appendix-unchanged'})
            continue
        m = sec_re.match(t)
        assert m, (i, t)
        old_num = cn2int(m.group(1)); rest = m.group(2)
        k += 1
        assert old_num == k, (i, t, 'expected seq', k)
        new = f'{chapter}.{k} {rest}'
        assert len(p.runs) == 1, (i, 'multi-run heading', len(p.runs))
        p.runs[0].text = new
        mapping.append({'para': i, 'chapter': chapter, 'k': k, 'old': t, 'new': new})
        headings.append({'para': i, 'old': t, 'new': new})

assert len(mapping) == 62, len(mapping)
assert len(headings) == 82, len(headings)

# TOC pairing: TOC paras are before first H1, contain a tab run
first_h1 = min(h['para'] for h in headings)
toc_paras = []
for i, p in enumerate(d.paragraphs[:first_h1]):
    if '\t' in p.text and len(p.runs) == 3:
        toc_paras.append((i, p))
assert len(toc_paras) == 82, len(toc_paras)
toc_changes = 0
for (i, p), h in zip(toc_paras, headings):
    title = p.runs[0].text
    assert title == h['old'], (i, repr(title), repr(h['old']))
    if h['new'] != h['old']:
        p.runs[0].text = h['new']
        toc_changes += 1

d.save(OUT)
json.dump({'mapping': mapping, 'headings': headings, 'toc_title_changes': toc_changes},
          open('/home/hatch/workspace/challenge_cup_rice/renumber_work/mapping.json','w'),
          ensure_ascii=False, indent=1)
print('renumbered body headings:', len(mapping))
print('TOC title runs updated:', toc_changes)
print('saved:', OUT)
