"""HK3 Word 說明（Doc3）共用的小工具：字型、段落、圖、公式、表格。"""
import io

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from matplotlib.figure import Figure

####################################################################
### Word 說明（Doc3）：原本放在 mkNOTE 那個字串裡、按 Doc3 時取出來執行；這裡直接是一般的函式，內容相同
####################################################################

def HK3_tx(s):
    # 給 matplotlib mathtext 的 LaTeX：程式碼裡用 @ 代替反斜線（例如 @frac），這裡換回來。
    # 這樣整段 Word 程式碼完全沒有反斜線，放在一般三引號字串裡也不會被跳脫字元弄壞
    return s.replace('@', chr(92))

def HK3_doc_fonts(doc):
    # 讓英文用 Calibri、中文用微軟正黑體（沒有這個字型的電腦會自動換成系統的中文字型，不會變方塊）
    for st in doc.styles:
        try:
            rpr = st.element.get_or_add_rPr()
        except Exception:
            rpr = None
        if rpr is None:
            continue
        rf = rpr.find(qn('w:rFonts'))
        if rf is None:
            rf = OxmlElement('w:rFonts')
            rpr.insert(0, rf)
        for att in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
            if rf.get(qn(att)) is not None:
                del rf.attrib[qn(att)]
        rf.set(qn('w:ascii'), 'Calibri')
        rf.set(qn('w:hAnsi'), 'Calibri')
        rf.set(qn('w:eastAsia'), 'Microsoft JhengHei')
    doc.styles['Normal'].font.size = Pt(11)

def HK3_H(doc, text, level=1):
    return doc.add_heading(text, level=level)

def HK3_P(doc, text, size=None, align=None, italic=False, color=None, style=None):
    # 段落；用 ** 包起來的文字會變粗體，例如 '這是 **重點** 文字'
    p = doc.add_paragraph(style=style)
    parts = text.split('**')
    for i, part in enumerate(parts):
        if part == '':
            continue
        r = p.add_run(part)
        r.bold = (i % 2 == 1)
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = RGBColor(*color)
    if align == 'center':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p

def HK3_BUL(doc, text, size=None):
    return HK3_P(doc, text, size=size, style='List Bullet')

def HK3_fig_png(fig, dpi=150):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=dpi, bbox_inches='tight', facecolor='white')
    buf.seek(0)
    return buf

def HK3_FIG(doc, fig, width=6.3, caption=None, dpi=150):
    # 圖：matplotlib Figure -> 記憶體中的 png -> Word（不在硬碟留下暫存檔）
    doc.add_picture(HK3_fig_png(fig, dpi), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if caption:
        HK3_P(doc, caption, size=9, align='center', italic=True, color=(90, 90, 90))

def HK3_eq_fig(lines, fontsize, dy):
    # 公式：用 matplotlib mathtext 把 LaTeX 算式畫成圖。lines 裡的 @ 代表反斜線（見 HK3_tx）
    fig = Figure(figsize=(8, dy * len(lines) + 0.05))
    for i, ln in enumerate(lines):
        fig.text(0.02, 1.0 - (i + 0.5) / len(lines), HK3_tx(ln), fontsize=fontsize, ha='left', va='center')
    return fig

def HK3_EQ(doc, lines, fontsize=16, width=6.0, dy=0.55):
    HK3_FIG(doc, HK3_eq_fig(lines, fontsize, dy), width=width, dpi=200)

def HK3_TBL(doc, header, rows, widths=None, size=9, caption=None):
    # 表格（Table Grid 樣式、灰底粗體表頭）
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.text = ''
        r = c.paragraphs[0].add_run(str(h))
        r.bold = True
        r.font.size = Pt(size)
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:color'), 'auto')
        shd.set(qn('w:fill'), 'D9E2F3')
        c._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ''
            r = cells[j].paragraphs[0].add_run(str(v))
            r.font.size = Pt(size)
    if widths:
        for row in t.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Inches(w)
    if caption:
        HK3_P(doc, caption, size=9, align='center', italic=True, color=(90, 90, 90))
    return t
