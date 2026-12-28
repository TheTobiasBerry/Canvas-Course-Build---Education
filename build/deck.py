"""Build one editable unit deck from units/<unit>/deck.txt.

Outputs <file>.pptx (editable, imports into Canva), <file>.pdf (classroom copy) and slides.md.
Usage: python3 build/deck.py units/09-civil-rights
Slide kinds: photo (navy, archival image), text, compare, choice, close (navy, no image).
Speaker notes carry TEKS codes, sources and image credits only. They never hold scripts or answers.
"""
import re, sys, pathlib, subprocess
from source import deck as read_deck
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.enum.text import MSO_ANCHOR

PX = 9525                                   # 1280 x 720 px canvas at 96 dpi
NAVY, WHITE, GOLD = "0D1B2A", "FFFFFF", "FFCE76"
TEAL, INK, MIST = "00645E", "102844", "DEE7F2"
FD = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"   # Verdana-compatible widths


def wrap(text, width, size):
    f = ImageFont.truetype(FD % "", size); out = [""]
    for w in text.split():
        t = (out[-1] + " " + w).strip()
        if f.getlength(t) > width and out[-1]: out.append(w)
        else: out[-1] = t
    return "\n".join(out)


def lines_needed(text, width, size, bold):
    f = ImageFont.truetype(FD % ("-Bold" if bold else ""), size)
    n = 0
    for para in text.split("\n"):
        cur = ""; n += 1
        for w in para.split():
            t = (cur + " " + w).strip()
            if f.getlength(t) > width - 4 and cur:
                n += 1; cur = w
            else:
                cur = t
    return n


class Deck:
    def __init__(self, unit):
        self.dir = pathlib.Path(unit)
        self.d = read_deck(self.dir / "deck.txt")
        self.p = Presentation()
        self.p.slide_width, self.p.slide_height = Emu(1280 * PX), Emu(720 * PX)
        for part in self.p.part.package.iter_parts():
            if "theme" in str(part.partname):    # links read as pale text on navy
                part._blob = re.sub(rb'(<a:(?:hlink|folHlink)><a:srgbClr val=")[0-9A-F]{6}', rb'\g<1>' + MIST.encode(), part.blob)
        self.slides = [(m, s) for m in self.d["meetings"] for s in m["slides"]]
        self.warn, self.md = [], [f"# {self.d['title']}\n"]

    def put(self, s, x, y, w, h, text, size, color, bold=False, link=None, floor=None):
        """Place text, shrinking only as far as floor. Report anything that still overflows."""
        floor = floor or size
        while size > floor and lines_needed(text, w, size, bold) * size * 1.25 > h:
            size -= 1
        need = lines_needed(text, w, size, bold) * size * 1.25
        if need > h + 2:
            self.warn.append(f"slide {self.n}: overflow {need:.0f}>{h}px at {size}px: {text[:50]}")
        b = s.shapes.add_textbox(*(Emu(int(v * PX)) for v in (x, y, w, h)))
        t = b.text_frame; t.word_wrap = True; t.vertical_anchor = MSO_ANCHOR.TOP
        t.margin_left = t.margin_right = t.margin_top = t.margin_bottom = 0
        for i, para in enumerate(text.split("\n")):
            q = t.paragraphs[0] if i == 0 else t.add_paragraph()
            q.line_spacing = 1.03
            r = q.add_run(); r.text = para
            r.font.size, r.font.bold, r.font.name = Pt(size * 0.75), bold, "Verdana"
            r.font.color.rgb = RGBColor.from_string(color)
            if link:
                r.hyperlink.address = link
                # Keep the run's own color. The default link blue cannot be read on navy.
                r._r.rPr.find(qn("a:hlinkClick")).append(parse_xml(
                    '<a:extLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:ext uri="{A12FA001-AC4F-418D-AE19-62706E023703}">'
                    '<ahyp:hlinkClr xmlns:ahyp="http://schemas.microsoft.com/office/drawing/2018/hyperlinkcolor" val="tx"/></a:ext></a:extLst>'))
        return b

    def build(self):
        layout = self.p.slide_layouts[5]    # Title Only keeps a real title for screen readers
        for self.n, (m, d) in enumerate(self.slides, 1):
            s = self.p.slides.add_slide(layout)
            dark = d["kind"] in ("photo", "close")
            s.background.fill.solid(); s.background.fill.fore_color.rgb = RGBColor.from_string(NAVY if dark else WHITE)
            body, acc, x = (WHITE, GOLD, 48) if dark else (INK, TEAL, 60)
            photo = d["kind"] == "photo"
            tw = 630 if photo else 1160
            # The title goes first so reading order starts with it.
            t = s.shapes.title
            t.left, t.top, t.width, t.height = (Emu(v * PX) for v in (x, 88, tw, 118))
            tf = t.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.TOP
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            size = 44
            while lines_needed(d["title"], tw, size, True) > (2 if photo else 1) and size > 34:
                size -= 1
            if lines_needed(d["title"], tw, size, True) > 2:
                self.warn.append(f"slide {self.n}: long title")
            r = tf.paragraphs[0].add_run(); r.text = d["title"]
            tf.paragraphs[0].alignment = 1
            r.font.size, r.font.bold, r.font.name = Pt(size * .75), True, "Verdana"
            r.font.color.rgb = RGBColor.from_string(body)
            self.put(s, x, 39, 900 if not photo else 640, 30, f"{self.d['unit']}.{m['n']}  /  {m['name']}", 20, acc, True, floor=17)
            notes = [f"TEKS {m['teks']}"] + m["sources"]
            if photo:
                self.put(s, x, 216, 630, 232, d["body"], 26, WHITE, floor=22)
                self.put(s, x, 466, 630, 188, d["prompt"], 25, GOLD, True, floor=21)
                im = d["img"]; path = self.dir / "images" / im["file"]; cy = 592
                if path.exists():
                    w, h = Image.open(path).size
                    k = min(528 / w, 535 / h); w, h = w * k, h * k
                    pic = s.shapes.add_picture(str(path), *(Emu(int(v * PX)) for v in (714 + (528 - w) / 2, 42 + (535 - h) / 2, w, h)))
                    cy = 42 + (535 + h) / 2 + 14
                    pic._element.nvPicPr.cNvPr.set("descr", im["alt"])
                else:
                    self.warn.append(f"slide {self.n}: missing image {im['file']}")
                self.put(s, 714, cy, 528, 66, wrap(im["caption"], 500, 17), 17, MIST, link=im.get("url"), floor=15)
                notes.append(f"Image credit: {im['caption']} {im.get('url','')} {im.get('license','')}".strip())
            elif d["kind"] in ("text", "close"):
                a, b = d["body"]
                self.put(s, x, 190, 1150, 170, a, 28, body, floor=25)
                self.put(s, x, 374, 1150, 170, b, 28, body, floor=25)
            elif d["kind"] == "compare":
                for i, (h, tx) in enumerate(d["cols"]):
                    self.put(s, x + i * 605, 190, 550, 68, h, 27, acc, True, floor=23)
                    self.put(s, x + i * 605, 270, 550, 270, tx, 26, body, floor=23)
            elif d["kind"] == "choice":
                self.put(s, x, 180, 1150, 150, d["stem"], 27, body, floor=24)
                self.put(s, x, 345, 1150, 200, "\n".join(f"{chr(65+i)}.   {o}" for i, o in enumerate(d["options"])), 26, body, floor=22)
            elif d["kind"] == "source":
                if d.get("src"):
                    q, by = d["src"]
                    bar = s.shapes.add_shape(1, *(Emu(int(v * PX)) for v in (x, 186, 6, 356)))
                    bar.fill.solid(); bar.fill.fore_color.rgb = RGBColor.from_string(TEAL); bar.line.fill.background()
                    self.put(s, x + 26, 186, 610, 290, q, 34 if len(q) < 170 else 30 if len(q) < 230 else 27, body, floor=22)
                    self.put(s, x + 26, 486, 610, 56, by, 19, acc, True, floor=17)
                    notes.append(f"Source: {by}")
                else:
                    im = d["img"]; path = self.dir / "images" / im["file"]
                    w, h = Image.open(path).size; k = min(640 / w, 368 / h); w, h = w * k, h * k
                    pic = s.shapes.add_picture(str(path), *(Emu(int(v * PX)) for v in (x, 176, w, h)))
                    pic._element.nvPicPr.cNvPr.set("descr", im["alt"])
                    self.put(s, 742, 484, 478, 62, im["caption"], 17, acc, True, floor=14)
                    notes.append(f"Image credit: {im['caption']} {im.get('url','')} {im.get('license','')}".strip())
                self.put(s, 742, 186, 478, 356 if d.get("src") else 290, "\n".join(f"{i}.  {o}" for i, o in enumerate(d["options"], 1)), 26, body, floor=22)
            else:
                raise ValueError(d["kind"])
            if not photo:
                self.put(s, x, 562, 1155, 96, d["prompt"], 26, acc, True, floor=22)
            foot = WHITE if dark else INK
            self.put(s, x, 673, 550, 24, f"America in Motion  /  Unit {self.d['unit']}", 16, foot, True)
            self.put(s, 1110, 673, 130, 24, f"{self.n:02d} of {len(self.slides)}", 16, foot, True)
            s.notes_slide.notes_text_frame.text = "\n".join(notes)
            self.text_md(d)
        self.p.core_properties.title = f"Unit {self.d['unit']}: {self.d['title']}"
        self.p.core_properties.author = "America in Motion"
        self.p.core_properties.language = "en-US"
        out = self.dir / (self.d["file"] + ".pptx")
        self.p.save(out)
        (self.dir / "slides.md").write_text("\n".join(self.md))
        subprocess.run(["soffice", f"-env:UserInstallation=file:///tmp/soffice-{self.dir.name}", "--headless", "--convert-to", 'pdf:impress_pdf_Export:{"UseTaggedPDF":{"type":"boolean","value":"true"},"ExportNotes":{"type":"boolean","value":"false"}}',
                        "--outdir", str(self.dir), str(out)], check=True, capture_output=True)
        print(f"{self.dir.name}: {len(self.slides)} slides, {len(self.warn)} warnings")
        for w in self.warn: print("  ", w)

    def text_md(self, d):
        o = [f"## {self.n}. {d['title']}"]
        if d["kind"] == "compare":
            for h, t in d["cols"]: o += [f"**{h}**", t]
        elif d["kind"] == "choice":
            o += [d["stem"], "\n".join(f"- {chr(65+i)}. {x}" for i, x in enumerate(d["options"]))]
        elif d["kind"] == "source":
            if d.get("src"): o += [f"“{d['src'][0].strip('“”')}”", d["src"][1]]
            else: o.append(f"Image: {d['img']['alt']} Credit: {d['img']['caption']}")
            o.append("\n".join(f"- {i}. {x}" for i, x in enumerate(d["options"], 1)))
        else:
            o += d["body"] if isinstance(d["body"], list) else [d["body"]]
        o.append(f"**{d['prompt']}**")
        if d["kind"] == "photo":
            o.append(f"Image: {d['img']['alt']} Credit: {d['img']['caption']}")
        self.md.append("\n\n".join(o) + "\n")


if __name__ == "__main__":
    for u in sys.argv[1:]:
        Deck(u).build()
