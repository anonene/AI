import subprocess, re, sys, json
pdf=sys.argv[1]
out=subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout
pages=out.split('\f')
if pages and not pages[-1].strip(): pages=pages[:-1]
print('physical pages:', len(pages))
def footer_num(pg):
    lines=[l.strip() for l in pg.splitlines() if l.strip()]
    for l in reversed(lines[-4:]):
        m=re.match(r'^—\s*(.+?)\s*—$', l)
        if m: return m.group(1)
    return None
info=[]
for i,pg in enumerate(pages):
    info.append({'phys':i+1,'footer':footer_num(pg)})
    print(i+1, 'footer:', footer_num(pg), '| first lines:', ' / '.join([l.strip()[:28] for l in pg.splitlines() if l.strip()][:2]))
json.dump(info, open('pages1.json','w'))
