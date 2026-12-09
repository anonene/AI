import fitz, cv2, numpy as np, os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn

SRC = '/home/hatch/workspace/user/files/____0_chj6.pdf'
COVER = '/home/hatch/workspace/cover_qianqing/千顷智割_封面.pptx'
BASE = '/home/hatch/workspace/cover_qianqing/convert'
BGDIR = os.path.join(BASE, 'bg_inpaint')
os.makedirs(BGDIR, exist_ok=True)
OUT = '/home/hatch/workspace/cover_qianqing/千顷智割_封面+全稿_可编辑.pptx'
DPI = 180
SCALE = DPI / 72

doc = fitz.open(SRC)
prs = Presentation(COVER)  # cover slide first, fully editable
blank = prs.slide_layouts[6]

def set_font(run, name):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:latin', 'a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set('typeface', name)

def infer_color(orig_bgr, bg_bgr, bbox, span_color):
    if span_color:
        return RGBColor((span_color >> 16) & 255, (span_color >> 8) & 255, span_color & 255)
    x0, y0, x1, y1 = [int(v * SCALE) for v in bbox]
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(orig_bgr.shape[1], x1); y1 = min(orig_bgr.shape[0], y1)
    if x1 <= x0 or y1 <= y0:
        return RGBColor(0xF7, 0xE2, 0xA8)
    o = orig_bgr[y0:y1, x0:x1].reshape(-1, 3).astype(np.int16)
    b = bg_bgr[y0:y1, x0:x1].reshape(-1, 3).astype(np.int16)
    diff = np.abs(o - b).sum(axis=1)
    if len(diff) == 0 or diff.max() < 60:
        return RGBColor(0xF7, 0xE2, 0xA8)
    # pixels most different from inpainted background are glyph cores
    thresh = max(60, np.percentile(diff, 92))
    sel = o[diff >= thresh]
    if len(sel) == 0:
        sel = o[np.argsort(diff)[-max(1, len(diff)//20):]]
    med = np.median(sel, axis=0)  # BGR
    return RGBColor(int(med[2]), int(med[1]), int(med[0]))

for pno, page in enumerate(doc):
    pix = page.get_pixmap(dpi=DPI)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    orig = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR if pix.n == 4 else cv2.COLOR_RGB2BGR)
    mask = np.zeros((pix.height, pix.width), dtype=np.uint8)
    td = page.get_text('dict')
    spans_all = []
    for block in td['blocks']:
        if block['type'] != 0:
            continue
        for line in block['lines']:
            for span in line['spans']:
                if not span['text'].strip():
                    continue
                spans_all.append(span)
                x0, y0, x1, y1 = [int(v * SCALE) for v in span['bbox']]
                pad = max(2, int(span['size'] * SCALE * 0.08))
                cv2.rectangle(mask, (max(0, x0 - pad), max(0, y0 - pad)),
                              (min(pix.width, x1 + pad), min(pix.height, y1 + pad)), 255, -1)
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=1)
    bg = cv2.inpaint(orig, mask, 7, cv2.INPAINT_TELEA)
    bg_path = os.path.join(BGDIR, f'page-{pno+1:02d}.jpg')
    cv2.imwrite(bg_path, bg, [cv2.IMWRITE_JPEG_QUALITY, 88])

    slide = prs.slides.add_slide(blank)
    pic = slide.shapes.add_picture(bg_path, 0, 0, width=prs.slide_width, height=prs.slide_height)
    pic.name = f'背景视觉层-原PDF第{pno+1}页'

    # line-level editable text boxes
    for block in td['blocks']:
        if block['type'] != 0:
            continue
        for line in block['lines']:
            spans = [s for s in line['spans'] if s['text'].strip()]
            if not spans:
                continue
            x0, y0, x1, y1 = line['bbox']
            box = slide.shapes.add_textbox(Inches(x0 / 72), Inches(y0 / 72),
                                           Inches(max((x1 - x0) / 72 + 0.08, 0.1)),
                                           Inches(max((y1 - y0) / 72, 0.08)))
            box.name = '可编辑文字'
            tf = box.text_frame
            tf.word_wrap = False
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            p = tf.paragraphs[0]
            p.line_spacing = 1.0
            for span in spans:
                run = p.add_run()
                run.text = span['text']
                run.font.size = Pt(span['size'])
                fname = span['font'].split('+')[-1]
                run.font.bold = ('Heavy' in fname or 'Bold' in fname or 'W27' in fname or '-B' in fname)
                run.font.color.rgb = infer_color(orig, bg, span['bbox'], span['color'])
                set_font(run, fname)
    print(f'page {pno+1}/30 done, spans={len(spans_all)}')

prs.save(OUT)
print(OUT, 'slides=', len(prs.slides.__iter__.__self__._sldIdLst))
