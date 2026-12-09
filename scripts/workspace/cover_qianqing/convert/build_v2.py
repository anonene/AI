import fitz, cv2, numpy as np, os, sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn

SRC = '/home/hatch/workspace/user/files/____0_chj6.pdf'
BASE = '/home/hatch/workspace/cover_qianqing/convert'
BGDIR = os.path.join(BASE, 'bg_v2')
os.makedirs(BGDIR, exist_ok=True)
PAGES = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else [0, 1]
OUT = sys.argv[2] if len(sys.argv) > 2 else '/home/hatch/workspace/cover_qianqing/千顷智割_前两页_可编辑_v2.pptx'
DPI = 200
SCALE = DPI / 72

FONT_FAMILY = {
    'DreamHanSerifCN-W27': 'Dream Han Serif CN W27',
    'OPPOSans-M': 'OPPOSans M',
    'OPPOSans-B': 'OPPOSans B',
    'FZQKBYSJW--GB1-0': 'FZQingKeBenYueSongS-R-GB',
    'HONORSansCN-Medium': 'HONOR Sans CN Medium',
    'HONORSansCN-Heavy': 'HONOR Sans CN Heavy',
    'HONORSansCN-Bold': 'HONOR Sans CN Bold',
    'HONORSansCN-Regular': 'HONOR Sans CN',
    'Slidefontliuyun-Regular': 'Slidefontliuyun',
    'DengXian': 'DengXian',
    'DengXian-Light': 'DengXian Light',
    'DengXian-Bold': 'DengXian',
    'Sarasa-Gothic-SC-Bold-Italic': 'Sarasa Gothic SC',
    'FZZJ-LJDFONT': 'FZZJ-LJDFONT',
    'FZZCHJW--GB1-0': 'FZZhengHeiS-B-GB',
    'ArialMT': 'Arial',
    'Wingdings-Regular': 'Wingdings',
}

doc = fitz.open(SRC)
if os.environ.get('COVER'):
    prs = Presentation('/home/hatch/workspace/cover_qianqing/千顷智割_封面.pptx')
    for slide in prs.slides:
        for shape in slide.shapes:
            try:
                shape.shadow.inherit = False
            except Exception:
                pass
            if not shape.has_text_frame:
                continue
            for para in shape.text_frame.paragraphs:
                for run in para.runs:
                    raw = run.font.name
                    if raw in FONT_FAMILY:
                        run.font.name = FONT_FAMILY[raw]
                        rPr = run._r.get_or_add_rPr()
                        for tag in ('a:latin', 'a:ea', 'a:cs'):
                            el = rPr.find(qn(tag))
                            if el is not None:
                                el.set('typeface', FONT_FAMILY[raw])
                    run.font.bold = False
else:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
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

def set_outline(run, width_pt=2.0, hexcolor='FFFFFF'):
    rPr = run._r.get_or_add_rPr()
    # remove existing line
    for el in rPr.findall(qn('a:ln')):
        rPr.remove(el)
    ln = rPr.makeelement(qn('a:ln'), {'w': str(int(width_pt * 12700)), 'cap': 'rnd'})
    fill = ln.makeelement(qn('a:solidFill'), {})
    clr = fill.makeelement(qn('a:srgbClr'), {'val': hexcolor})
    fill.append(clr)
    ln.append(fill)
    rPr.insert(0, ln)

def infer_color(orig_bgr, bg_bgr, bbox, span_color):
    if span_color:
        return RGBColor((span_color >> 16) & 255, (span_color >> 8) & 255, span_color & 255)
    x0, y0, x1, y1 = [int(v * SCALE) for v in bbox]
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(orig_bgr.shape[1], x1); y1 = min(orig_bgr.shape[0], y1)
    if x1 <= x0 or y1 <= y0:
        return RGBColor(0xF7, 0xE2, 0xA8)
    roi_img = orig_bgr[y0:y1, x0:x1]
    roi = roi_img.reshape(-1, 3).astype(np.float32)
    if len(roi) < 30:
        return RGBColor(0xF7, 0xE2, 0xA8)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(roi, 3, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=3)
    # background = cluster dominating the bbox border; text = farthest other cluster
    border = np.concatenate([roi_img[0], roi_img[-1], roi_img[:, 0], roi_img[:, -1]]).astype(np.float32)
    d = np.linalg.norm(border[:, None, :] - centers[None, :, :], axis=2)
    dom = int(np.bincount(np.argmin(d, axis=1), minlength=3).argmax())
    best, best_score = dom, -1
    for i in range(3):
        if i == dom:
            continue
        dist = float(np.linalg.norm(centers[i] - centers[dom]))
        score = dist * np.sqrt(counts[i] / len(roi))
        if score > best_score:
            best, best_score = i, score
    c = centers[best].astype(float)  # BGR
    if centers[dom].mean() > 150:  # dark text on bright pill: deepen anti-aliased cluster
        c = c * 0.45
    return RGBColor(int(c[2]), int(c[1]), int(c[0]))

for pno in PAGES:
    page = doc[pno]
    pix = page.get_pixmap(dpi=DPI)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    orig = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR if pix.n == 4 else cv2.COLOR_RGB2BGR)
    mask = np.zeros((pix.height, pix.width), dtype=np.uint8)
    td = page.get_text('dict')
    for block in td['blocks']:
        if block['type'] != 0:
            continue
        for line in block['lines']:
            for span in line['spans']:
                if not span['text'].strip():
                    continue
                x0, y0, x1, y1 = [int(round(v * SCALE)) for v in span['bbox']]
                # exact bbox only, no pad: avoids eating pill/panel edges
                cv2.rectangle(mask, (max(0, x0), max(0, y0)),
                              (min(pix.width, x1), min(pix.height, y1)), 255, -1)
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)
    bg = cv2.inpaint(orig, mask, 3, cv2.INPAINT_TELEA)
    # flat-background spans: replace inpaint streaks with border median colour
    for block in td['blocks']:
        if block['type'] != 0:
            continue
        for line in block['lines']:
            for span in line['spans']:
                if not span['text'].strip():
                    continue
                x0, y0, x1, y1 = [int(round(v * SCALE)) for v in span['bbox']]
                x0 = max(2, x0); y0 = max(2, y0)
                x1 = min(pix.width - 2, x1); y1 = min(pix.height - 2, y1)
                if x1 <= x0 or y1 <= y0:
                    continue
                border = np.concatenate([
                    orig[y0-2:y0, x0:x1].reshape(-1, 3),
                    orig[y1:y1+2, x0:x1].reshape(-1, 3),
                    orig[y0:y1, x0-2:x0].reshape(-1, 3),
                    orig[y0:y1, x1:x1+2].reshape(-1, 3),
                ]).astype(np.float32)
                med = np.median(border, axis=0)
                if border.std(axis=0).mean() < 28 and med.mean() < 80:
                    bg[y0:y1, x0:x1] = med.astype(np.uint8)
                elif med.mean() > 120 and x1 - x0 > 20 and span['size'] >= 24:
                    # bright pill/banner: solid fill, no inpaint trapezoid or streaks
                    bg[y0:y1, x0:x1] = med.astype(np.uint8)
    if pno == 19:
        # timeline dates sit on flat dark green; wipe inpaint trapezoids
        for block in td['blocks']:
            if block['type'] != 0:
                continue
            for line in block['lines']:
                for span in line['spans']:
                    if span['bbox'][0] < 320 and span['bbox'][1] > 110 and span['size'] >= 16:
                        x0, y0, x1, y1 = [int(round(v * SCALE)) for v in span['bbox']]
                        for yy in range(max(0, y0-6), min(pix.height, y1+2)):
                            bg[yy, int(50*SCALE):int(315*SCALE)] = np.array([31, 53, 6], dtype=np.uint8)
    bg_path = os.path.join(BGDIR, f'page-{pno+1:02d}.jpg')
    cv2.imwrite(bg_path, bg, [cv2.IMWRITE_JPEG_QUALITY, 90])

    slide = prs.slides.add_slide(blank)
    pic = slide.shapes.add_picture(bg_path, 0, 0, width=prs.slide_width, height=prs.slide_height)
    pic.name = f'背景视觉层-原PDF第{pno+1}页'
    pic.shadow.inherit = False

    all_spans = [s for b in td['blocks'] if b['type'] == 0 for l in b['lines'] for s in l['spans'] if s['text'].strip()]
    def is_outline_layer(span):
        if span['color'] != 0:
            return False
        for other in all_spans:
            if other is span or other['text'] != span['text'] or other['color'] == 0:
                continue
            ox = max(0, min(span['bbox'][2], other['bbox'][2]) - max(span['bbox'][0], other['bbox'][0]))
            oy = max(0, min(span['bbox'][3], other['bbox'][3]) - max(span['bbox'][1], other['bbox'][1]))
            area = max(1, (span['bbox'][2]-span['bbox'][0]) * (span['bbox'][3]-span['bbox'][1]))
            if ox * oy / area > 0.8:
                return True
        return False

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
            box.shadow.inherit = False
            tf = box.text_frame
            tf.word_wrap = False
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            p = tf.paragraphs[0]
            p.line_spacing = 1.0
            for span in spans:
                run = p.add_run()
                run.text = span['text']
                run.font.size = Pt(span['size'] + 2 if (pno == 19 and span['bbox'][0] < 320 and span['bbox'][1] > 110 and span['size'] >= 16) else span['size'])
                raw = span['font'].split('+')[-1]
                # weight is already in the font itself; no synthetic bold
                run.font.bold = bool(span['flags'] & 16) and 'Bold' not in raw and 'Heavy' not in raw
                # yellow pill headline numbers are heavy in the original
                if (raw == 'HONORSansCN-Medium' and span['size'] >= 24
                        and 80 < span['bbox'][1] < 170):
                    run.font.bold = True
                if '年' in span['text'] and any(ch.isdigit() for ch in span['text']) and span['size'] >= 16:
                    run.font.bold = True
                if pno == 19 and span['bbox'][0] < 320 and span['bbox'][1] > 110 and span['size'] >= 16:
                    run.font.bold = True
                run.font.italic = bool(span['flags'] & 2)
                if is_outline_layer(span):
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                    set_outline(run, width_pt=max(1.5, span['size'] * 0.09))
                elif pno == 19 and span['bbox'][0] < 320 and span['bbox'][1] > 110 and span['size'] >= 16:
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                else:
                    run.font.color.rgb = infer_color(orig, bg, span['bbox'], span['color'])
                set_font(run, FONT_FAMILY.get(raw, raw))
    print(f'page {pno+1} done')

prs.save(OUT)
print(OUT)
