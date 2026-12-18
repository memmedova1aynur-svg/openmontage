"""Build an editable PPTX (one 1080x1920 slide per cover): baked background PNG + native text/shapes."""
import os, sys
import cover
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

PX = 9525  # EMU per px
SPECS = [  # (tpl, title, photo, file label)
    (f'{c}{n}', t, p, f'{c}{n} {lab}')
    for n in '12345'
    for c, t, p, lab in [('L', 'Dolu cədvəl uşağı həyata hazırlayırmı?', 'p_dolu.png', 'Sol bordo'),
                         ('M', 'Qeysəriyyə, yoxsa təbii doğuş?', 'p_dogus.png', 'Orta krem'),
                         ('R', 'Uşağın bağçaya hazırlığı', 'p_bagca.png', 'Sağ çəhrayı')]
]
SPECS.sort(key=lambda s: s[0])


def e(v):
    return Emu(int(round(v * PX)))


def rgb(c):
    return RGBColor(*[int(x) for x in c[:3]])


def build(out, bgdir):
    os.makedirs(bgdir, exist_ok=True)
    prs = Presentation()
    prs.slide_width, prs.slide_height = e(cover.W), e(cover.H)
    blank = prs.slide_layouts[6]
    for tpl, title, photo, label in SPECS:
        cover.REC = []
        im = cover.TPL[tpl](title, photo)
        rec, cover.REC = cover.REC, None
        bg = f'{bgdir}/{tpl}_bg.png'; im.save(bg)
        sl = prs.slides.add_slide(blank)
        sl.shapes.add_picture(bg, 0, 0, e(cover.W), e(cover.H))
        for r in rec:
            if r['t'] == 'shape':
                x0, y0, x1, y1 = r['box']
                kind = MSO_SHAPE.OVAL if r['kind'] == 'ellipse' else (
                    MSO_SHAPE.ROUNDED_RECTANGLE if r['radius'] else MSO_SHAPE.RECTANGLE)
                sh = sl.shapes.add_shape(kind, e(x0), e(y0), e(x1 - x0), e(y1 - y0))
                if r['radius']:
                    sh.adjustments[0] = min(0.5, r['radius'] / min(x1 - x0, y1 - y0))
                if r['fill'] is not None:
                    sh.fill.solid(); sh.fill.fore_color.rgb = rgb(r['fill'])
                else:
                    sh.fill.background()
                if r['outline'] is not None:
                    sh.line.color.rgb = rgb(r['outline']); sh.line.width = e(r['width'])
                else:
                    sh.line.fill.background()
                sh.shadow.inherit = False
            else:
                size = r['size']
                nlines = 1 if r['font'] == 'Montserrat' else max(1, round((len(r['text']) * 0 + 1)))
                h = size * r['lh'] * 4 + 10
                tb = sl.shapes.add_textbox(e(r['x']), e(r['y'] - size * 0.08), e(r['w']), e(h))
                tf = tb.text_frame; tf.word_wrap = True
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                tf.vertical_anchor = MSO_ANCHOR.TOP
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER if r['align'] == 'center' else PP_ALIGN.LEFT
                p.line_spacing = Pt(size * r['lh'] * 0.75)
                run = p.add_run(); run.text = r['text']
                fo = run.font; fo.name = r['font']; fo.size = Pt(size * 0.75)
                fo.bold = True
                fo.color.rgb = rgb(r['color'])
                if r.get('spacing'):
                    run._r.get_or_add_rPr().set('spc', str(int(r['spacing'] * 0.75 * 100)))
        sl.notes_slide.notes_text_frame.text = label
    prs.save(out)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
