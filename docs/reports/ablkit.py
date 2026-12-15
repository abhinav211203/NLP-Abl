"""Fill the SIT ABL-1 / ABL-2 report templates (.docx) with a report body.

Keeps the template's cover page, page border and table of contents; replaces the
title and the student rows, adds TOC rows for extra sections, writes the body,
adds a "P A G E n" footer, then fills the TOC page numbers from a LibreOffice render.
"""
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from xml.sax.saxutils import escape

from PIL import Image

TEXT_W = 9026  # A4 width minus 1" margins, in dxa
FONT = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" w:cs="Times New Roman"/>'
MONO = '<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:eastAsia="Courier New" w:cs="Courier New"/>'
SOFFICE = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"


class Doc:
    """Collects body XML, images and list definitions for one report."""

    def __init__(self):
        self.parts, self.images, self.lists = [], [], []

    # ------------------------------------------------------------ runs / paragraphs
    @staticmethod
    def runs(text, size=24, bold=False, italic=False, color=None, font=FONT):
        out = []
        for i, part in enumerate(re.split(r"\*\*", text)):
            if not part:
                continue
            b = bold or (i % 2 == 1)
            rpr = font + ("<w:b/><w:bCs/>" if b else "") + ("<w:i/><w:iCs/>" if italic else "") + \
                (f'<w:color w:val="{color}"/>' if color else "") + f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
            out.append(f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
        return "".join(out)

    def p(self, text="", size=24, bold=False, italic=False, align="both", before=0, after=120, line=360,
          ind="", keep_next=False, page_break=False, num=None, color=None, font=FONT, add=True):
        ppr = ("<w:keepNext/>" if keep_next else "") + ("<w:pageBreakBefore/>" if page_break else "")
        if num:
            ppr += f'<w:numPr><w:ilvl w:val="{num[1]}"/><w:numId w:val="{num[0]}"/></w:numPr>'
        ppr += f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>{ind}<w:jc w:val="{align}"/>'
        x = f"<w:p><w:pPr>{ppr}</w:pPr>{self.runs(text, size, bold, italic, color, font)}</w:p>"
        if add:
            self.parts.append(x)
        return x

    def h1(self, text):  # every main section starts on a new page, like the sample report
        self.p(text.upper(), size=28, bold=True, align="center", after=280, keep_next=True, page_break=True)

    def h2(self, text):
        self.p(text, size=24, bold=True, align="left", before=160, after=80, keep_next=True)

    def body(self, text):
        self.p(text)

    def caption(self, text):
        above_table = text.startswith("Table")  # a table caption must stay with its table
        self.p(text, size=20, bold=True, align="center", before=60 if not above_table else 160,
               after=240 if not above_table else 100, keep_next=above_table)

    # ------------------------------------------------------------ lists
    def numbered(self, items, letters=True):
        """items: list of str or (heading, [sub-items]). Renders 1. / a. like the sample report."""
        nid = 950 + len(self.lists)
        self.lists.append(nid)
        for it in items:
            head, subs = (it, []) if isinstance(it, str) else it
            self.p(head, num=(nid, 0), after=80, line=320, ind='<w:ind w:left="720" w:hanging="360"/>',
                   keep_next=bool(subs))
            for s in subs:
                self.p(s, num=(nid, 1 if letters else 0), after=60, line=320,
                       ind='<w:ind w:left="1080" w:hanging="360"/>')

    def bullets(self, items):
        nid = 950 + len(self.lists)
        self.lists.append(-nid)  # negative = bullet list
        for it in items:
            self.p(it, num=(nid, 0), after=60, line=320, ind='<w:ind w:left="720" w:hanging="360"/>')

    # ------------------------------------------------------------ tables
    def table(self, headers, rows, widths, size=20, fill="D9D9D9", bold_first_col=False, align="left"):
        assert sum(widths) == TEXT_W, (sum(widths), TEXT_W)
        border = '<w:tblBorders>' + "".join(
            f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            for s in ["top", "left", "bottom", "right", "insideH", "insideV"]) + '</w:tblBorders>'
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)

        def cell(t, w, head=False, bold=False):
            shade = f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if head else ""
            ps = "".join(self.p(line, size=size, bold=head or bold, align=align, after=0, line=260, add=False)
                         for line in str(t).split("\n"))
            return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shade}'
                    f'<w:tcMar><w:top w:w="60" w:type="dxa"/><w:left w:w="90" w:type="dxa"/>'
                    f'<w:bottom w:w="60" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tcMar></w:tcPr>{ps}</w:tc>')
        trs = ['<w:tr><w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>' +
               "".join(cell(h, w, True) for h, w in zip(headers, widths)) + "</w:tr>"]
        for r in rows:
            trs.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>' +
                       "".join(cell(c, w, bold=bold_first_col and i == 0) for i, (c, w) in enumerate(zip(r, widths))) + "</w:tr>")
        self.parts.append(f'<w:tbl><w:tblPr><w:tblW w:w="{TEXT_W}" w:type="dxa"/><w:jc w:val="center"/>{border}'
                          f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>')
        self.p("", after=60, line=240)

    def code(self, lines, size=16):
        """Pseudocode block: a single shaded, bordered cell in a monospace font (never split over pages)."""
        for l in lines:
            if len(l) > 88:
                print("  long code line:", len(l), l)
        ps = "".join(self.p(l if l else " ", size=size, align="left", after=0, line=250, font=MONO, add=False)
                     for l in lines)
        b = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="808080"/>' for s in ["top", "left", "bottom", "right"])
        self.parts.append(
            f'<w:tbl><w:tblPr><w:tblW w:w="{TEXT_W}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{b}</w:tblBorders>'
            f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid><w:gridCol w:w="{TEXT_W}"/></w:tblGrid><w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc>'
            f'<w:tcPr><w:tcW w:w="{TEXT_W}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
            f'<w:tcMar><w:top w:w="100" w:type="dxa"/><w:left w:w="140" w:type="dxa"/><w:bottom w:w="100" w:type="dxa"/>'
            f'<w:right w:w="140" w:type="dxa"/></w:tcMar></w:tcPr>{ps}</w:tc></w:tr></w:tbl>')
        self.p("", after=60, line=240)

    def flow(self, boxes, width=6600, new_page=True):
        """Vertical block diagram: bordered boxes joined by down arrows (as on the sample's design page)."""
        b = "".join(f'<w:{s} w:val="single" w:sz="8" w:space="0" w:color="000000"/>' for s in ["top", "left", "bottom", "right"])
        if new_page:  # keep the whole diagram on one page, as in the sample report
            self.p("", after=0, line=240, page_break=True)
        for i, (title, sub) in enumerate(boxes):
            inner = (self.p(title, size=20, bold=True, align="center", after=40, line=260, add=False, font=FONT) +
                     self.p(sub, size=18, align="center", after=0, line=260, add=False))
            self.parts.append(
                f'<w:tbl><w:tblPr><w:tblW w:w="{width}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{b}</w:tblBorders>'
                f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid><w:gridCol w:w="{width}"/></w:tblGrid>'
                f'<w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>'
                f'<w:shd w:val="clear" w:color="auto" w:fill="F7F7F7"/>'
                f'<w:tcMar><w:top w:w="120" w:type="dxa"/><w:bottom w:w="120" w:type="dxa"/></w:tcMar></w:tcPr>{inner}</w:tc></w:tr></w:tbl>')
            if i < len(boxes) - 1:
                self.p("↓", size=28, align="center", after=0, line=240, keep_next=True)
        self.p("", after=60, line=240)

    # ------------------------------------------------------------ images
    def image(self, path, width_in=6.0, crop=None, max_h_in=7.6):
        idx = len(self.images) + 1
        rid, name = f"rIdFig{idx}", f"fig{idx}.png"
        im = Image.open(path).convert("RGB")
        if crop:
            im = im.crop(crop)
        tmp = os.path.join(tempfile.mkdtemp(), name)
        im.save(tmp)
        self.images.append((rid, name, tmp))
        w, h = im.size
        cx = int(width_in * 914400)
        cy = int(cx * h / w)
        if cy > int(max_h_in * 914400):
            cx, cy = int(cx * max_h_in * 914400 / cy), int(max_h_in * 914400)
        b = '<a:ln w="6350"><a:solidFill><a:srgbClr val="808080"/></a:solidFill></a:ln>'
        self.parts.append(
            f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="60"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="{200 + idx}" name="Figure {idx}"/>'
            f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{200 + idx}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{b}</pic:spPr></pic:pic></a:graphicData></a:graphic>'
            f'</wp:inline></w:drawing></w:r></w:p>')

    def xml(self):
        return "".join(self.parts)


# ---------------------------------------------------------------- template filling
def _numbering(lists):
    absn = nums = ""
    for nid in lists:
        bullet = nid < 0
        nid = abs(nid)
        if bullet:
            lvls = ('<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/>'
                    '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl>')
        else:
            lvls = ('<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/>'
                    '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr>'
                    f'<w:rPr>{FONT}<w:b/><w:sz w:val="24"/></w:rPr></w:lvl>'
                    '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="lowerLetter"/><w:lvlText w:val="%2."/>'
                    '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="1080" w:hanging="360"/></w:pPr>'
                    f'<w:rPr>{FONT}<w:sz w:val="24"/></w:rPr></w:lvl>')
        absn += f'<w:abstractNum w:abstractNumId="{nid}"><w:multiLevelType w:val="multilevel"/>{lvls}</w:abstractNum>'
        nums += f'<w:num w:numId="{nid}"><w:abstractNumId w:val="{nid}"/></w:num>'
    return absn, nums


FOOTER = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
          '<w:p><w:pPr><w:jc w:val="right"/></w:pPr>'
          '<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:color w:val="4F6D8A"/><w:spacing w:val="40"/><w:sz w:val="20"/></w:rPr>'
          '<w:t xml:space="preserve">P A G E </w:t></w:r>'
          '<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:b/><w:sz w:val="20"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
          '<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:b/><w:sz w:val="20"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
          '<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:b/><w:sz w:val="20"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r>'
          '<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:b/><w:sz w:val="20"/></w:rPr><w:t>2</w:t></w:r>'
          '<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:b/><w:sz w:val="20"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r>'
          '</w:p></w:ftr>')


def _fill(template, out, title, students, toc, extra_toc, doc, pages=None):
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(template) as z:
        z.extractall(tmp)
    W = os.path.join(tmp, "word")
    d = open(os.path.join(W, "document.xml"), encoding="utf-8").read()

    # cover: title and students (template has exactly three student rows)
    assert "TITLE OF THE PROJECT" in d
    d = d.replace("TITLE OF THE PROJECT", escape(title.upper()))
    assert len(students) == 3
    # widen the student table so full names stay on one line (template: 1652 + 1882 dxa)
    i = d.find(">Student-1<")
    s, e = d.rfind("<w:tbl>", 0, i), d.find("</w:tbl>", i)
    t = (d[s:e].replace('<w:tblW w:w="3534"', '<w:tblW w:w="7000"').replace('<w:tblInd w:w="2559"', '<w:tblInd w:w="1013"')
         .replace('w:w="1652"', 'w:w="4400"').replace('w:w="1882"', 'w:w="2600"'))
    d = d[:s] + t + d[e:]
    # drop the empty spacer paragraphs between the student table and the academic year,
    # so a two-line title still leaves the whole cover on page 1
    t_end = d.find("</w:tbl>", d.find(">Student-3<")) + len("</w:tbl>")
    ay = d.find("cademic Year", t_end)
    seg = d[t_end:ay]
    seg = re.sub(r"<w:p [^>]*>(?:(?!</w:p>).)*?</w:p>",
                 lambda m: "" if not re.sub(r"\s", "", "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", m.group(0))))
                 and "<w:drawing" not in m.group(0) and "<w:sectPr" not in m.group(0) else m.group(0), seg, flags=re.S)
    d = d[:t_end] + seg + d[ay:]
    gap = '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:p>'
    for marker in [">Under the guidance of<", ">Department of Computer Science and<"]:
        k = d.rfind("<w:p ", 0, d.find(marker))
        d = d[:k] + gap + d[k:]
    # the template relies on blank lines to push the TOC to page 2; make it an explicit break
    k = d.rfind("<w:p ", 0, d.find(">Table of Contents<"))
    ppr = d.find("<w:pPr>", k)
    assert ppr != -1 and ppr < d.find(">Table of Contents<")
    d = d[:ppr + 7] + "<w:pageBreakBefore/>" + d[ppr + 7:]
    for i, (name, usn) in enumerate(students, 1):
        assert f">Student-{i}<" in d and f">1SI12CS00{i}<" in d
        d = d.replace(f">Student-{i}<", f">{escape(name.upper())}<").replace(f">1SI12CS00{i}<", f">{escape(usn.upper())}<")

    # TOC: clone the last row for extra sections
    last_toc = toc[-1][0]
    at = d.find(f">{escape(last_toc)}<")
    tbl_end = d.find("</w:tbl>", at)
    row_s = d.rfind("<w:tr ", 0, at)
    row = d[row_s:d.find("</w:tr>", at) + len("</w:tr>")]
    extra = "".join(row.replace(f">{escape(last_toc)}<", f">{escape(t)}<") for t, _ in extra_toc)
    d = d[:tbl_end] + extra + d[tbl_end:]
    if pages:
        for t, key in toc + extra_toc:
            i = d.find(f">{escape(t)}<")
            row_end = d.find("</w:tr>", i)
            p_end = d.rfind("</w:p>", i, row_end)
            num = (f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/>'
                   f'<w:sz w:val="26"/></w:rPr><w:t>{escape(pages.get(key, ""))}</w:t></w:r>')
            d = d[:p_end] + num + d[p_end:]

    # body: everything between the TOC table and the final sectPr
    toc_end = d.find("</w:tbl>", d.find(f">{escape(last_toc)}<")) + len("</w:tbl>")
    sect = d.rfind("<w:sectPr")
    d = d[:toc_end] + doc.xml() + d[sect:]

    # footer on every page except the cover
    open(os.path.join(W, "footer1.xml"), "w", encoding="utf-8").write(FOOTER)
    sect = d.rfind("<w:sectPr")
    so = d.find(">", sect) + 1
    d = d[:so] + '<w:footerReference w:type="default" r:id="rIdFooter1"/>' + d[so:]
    cols_end = d.find("/>", d.rfind("<w:cols ")) + 2
    d = d[:cols_end] + "<w:titlePg/>" + d[cols_end:]
    open(os.path.join(W, "document.xml"), "w", encoding="utf-8").write(d)

    rels_p = os.path.join(W, "_rels", "document.xml.rels")
    rels = open(rels_p, encoding="utf-8").read()
    add = '<Relationship Id="rIdFooter1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
    for rid, name, path in doc.images:
        shutil.copy(path, os.path.join(W, "media", name))
        add += f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{name}"/>'
    open(rels_p, "w", encoding="utf-8").write(rels.replace("</Relationships>", add + "</Relationships>"))
    ct_p = os.path.join(tmp, "[Content_Types].xml")
    ct = open(ct_p, encoding="utf-8").read()
    if 'Extension="png"' not in ct:
        ct = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
    ct = ct.replace("</Types>", '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
    open(ct_p, "w", encoding="utf-8").write(ct)

    num_p = os.path.join(W, "numbering.xml")
    nx = open(num_p, encoding="utf-8").read()
    absn, nums = _numbering(doc.lists)
    first = nx.find("<w:num ")
    nx = nx[:first] + absn + nx[first:] if first != -1 else nx.replace("</w:numbering>", absn + "</w:numbering>")
    nx = nx.replace("</w:numbering>", nums + "</w:numbering>")
    open(num_p, "w", encoding="utf-8").write(nx)

    core_p = os.path.join(tmp, "docProps", "core.xml")
    if os.path.exists(core_p):
        core = open(core_p, encoding="utf-8").read()
        core = re.sub(r"<dc:title>.*?</dc:title>", f"<dc:title>{escape(title)}</dc:title>", core)
        open(core_p, "w", encoding="utf-8").write(core)

    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(tmp):
            for f in files:
                full = os.path.join(base, f)
                z.write(full, os.path.relpath(full, tmp))  # files only: no folder entries
    shutil.rmtree(tmp)


def to_pdf(docx, outdir):
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", outdir, docx],
                   capture_output=True, timeout=300, check=True)
    return os.path.join(outdir, os.path.splitext(os.path.basename(docx))[0] + ".pdf")


def _find_pages(pdf_path, keys):
    import pymupdf as fitz
    pdf = fitz.open(pdf_path)
    starts = {}
    for i, page in enumerate(pdf):
        if i < 2:
            continue
        lines = [l.strip() for l in page.get_text().splitlines()
                 if l.strip() and not l.strip().startswith("P A G E")]  # footer comes first in the text layer
        head = " ".join(lines[:3]).upper()
        for k in keys:
            if k not in starts and head.startswith(k.upper()):
                starts[k] = i + 1
    n = len(pdf)
    order = sorted((p, k) for k, p in starts.items())
    pages = {}
    for j, (p, k) in enumerate(order):
        end = (order[j + 1][0] - 1) if j + 1 < len(order) else n
        pages[k] = str(p) if end <= p else f"{p}-{end}"
    return pages


def build(template, out_docx, out_pdf_dir, title, students, toc, extra_toc, make_doc):
    """toc / extra_toc: [(TOC row text, section heading as written in the body)]."""
    keys = [k for _, k in toc + extra_toc]
    _fill(template, out_docx, title, students, toc, extra_toc, make_doc())
    tmpdir = tempfile.mkdtemp()
    pages = _find_pages(to_pdf(out_docx, tmpdir), keys)
    missing = [k for k in keys if k not in pages]
    _fill(template, out_docx, title, students, toc, extra_toc, make_doc(), pages)
    pdf = to_pdf(out_docx, out_pdf_dir)
    shutil.rmtree(tmpdir)
    return pages, missing, pdf
