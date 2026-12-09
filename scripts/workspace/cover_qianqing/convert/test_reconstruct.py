import fitz, os, math, io
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from PIL import Image

SRC='/home/hatch/workspace/user/files/____0_chj6.pdf'
BASE='/home/hatch/workspace/cover_qianqing/convert'
IMGDIR=os.path.join(BASE,'imgs'); os.makedirs(IMGDIR,exist_ok=True)
doc=fitz.open(SRC)
prs=Presentation(); prs.slide_width=Inches(13.333); prs.slide_height=Inches(7.5)
blank=prs.slide_layouts[6]
cache={}

def image_path(xref, smask):
    key=(xref,smask)
    if key in cache: return cache[key]
    try:
        info=doc.extract_image(xref)
        data=info['image']; ext=info['ext']
    except Exception as e:
        print('extract fail',xref,e); cache[key]=None; return None
    if smask:
        try:
            base=Image.open(io.BytesIO(data)).convert('RGBA')
            mask_info=doc.extract_image(smask)
            mask=Image.open(io.BytesIO(mask_info['image'])).convert('L')
            if mask.size!=base.size: mask=mask.resize(base.size)
            base.putalpha(mask)
            path=os.path.join(IMGDIR,f'{xref}_{smask}.png'); base.save(path)
        except Exception as e:
            print('mask fail',xref,smask,e)
            path=os.path.join(IMGDIR,f'{xref}.{ext}'); open(path,'wb').write(data)
    else:
        if ext.lower() in ('jpg','jpeg','png'):
            path=os.path.join(IMGDIR,f'{xref}.{ext}'); open(path,'wb').write(data)
        else:
            im=Image.open(io.BytesIO(data)).convert('RGBA')
            path=os.path.join(IMGDIR,f'{xref}.png'); im.save(path)
    cache[key]=path; return path

def set_font(run,name):
    run.font.name=name
    rPr=run._r.get_or_add_rPr()
    for tag in ('a:latin','a:ea','a:cs'):
        el=rPr.find(qn(tag))
        if el is None:
            el=rPr.makeelement(qn(tag),{}); rPr.append(el)
        el.set('typeface',name)

for pno in [0,1,8]:
    page=doc[pno]
    slide=prs.slides.add_slide(blank)
    # dark green base
    bg=slide.background.fill; bg.solid(); bg.fore_color.rgb=RGBColor(0x05,0x33,0x26)
    smasks={im[0]:im[1] for im in page.get_images(full=True)}
    for im in page.get_image_info(xrefs=True):
        xref=im['xref']
        if not xref: continue
        x0,y0,x1,y1=im['bbox']
        w,h=x1-x0,y1-y0
        if w<=0 or h<=0: continue
        # skip wildly transformed items for test (rotated collage etc.)
        a,b,c,d,e,f=im['transform']
        if abs(b)>0.01 or abs(c)>0.01:
            print('skip transformed',pno+1,xref,im['bbox'],im['transform'])
            continue
        path=image_path(xref, smasks.get(xref,0))
        if not path: continue
        try:
            slide.shapes.add_picture(path, Inches(x0/72), Inches(y0/72), width=Inches(w/72), height=Inches(h/72))
        except Exception as ex:
            print('pic fail',pno+1,xref,ex)
    # text spans on top
    td=page.get_text('dict')
    for block in td['blocks']:
        if block['type']!=0: continue
        for line in block['lines']:
            for span in line['spans']:
                text=span['text']
                if not text.strip(): continue
                x0,y0,x1,y1=span['bbox']
                box=slide.shapes.add_textbox(Inches(x0/72),Inches(y0/72),Inches(max((x1-x0)/72,0.05)),Inches(max((y1-y0)/72,0.05)))
                tf=box.text_frame; tf.word_wrap=False
                tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
                p=tf.paragraphs[0]; p.line_spacing=1.0
                run=p.add_run(); run.text=text
                run.font.size=Pt(span['size'])
                col=span['color']; run.font.color.rgb=RGBColor((col>>16)&255,(col>>8)&255,col&255)
                fname=span['font'].split('+')[-1]
                run.font.bold=('Heavy' in fname or 'Bold' in fname or 'W27' in fname)
                set_font(run,fname)
prs.save(os.path.join(BASE,'test_reconstruct.pptx'))
print('saved')
