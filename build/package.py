"""Assemble the importable Canvas course package from the editable sources.

Usage: python3 build/package.py            writes dist/America_in_Motion_Canvas_Course.imscc
Everything except the homepage imports unpublished, so nothing appears to students until the teacher publishes it.
"""
import csv, html, pathlib, re, sys, zipfile
from PIL import Image
from quiz import parse, assessment, meta, gid, images
from source import deck as read_deck
import lesson_plans

ROOT = pathlib.Path(__file__).resolve().parent.parent
E = html.escape
NAVY, GOLD, TEAL, INK = "#0D1B2A", "#FFCE76", "#00645E", "#102844"
XSD = 'xmlns="http://canvas.instructure.com/xsd/cccv1p0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://canvas.instructure.com/xsd/cccv1p0 https://canvas.instructure.com/xsd/cccv1p0.xsd"'
YEARS = {1: "1776–1791", 2: "1877–1900", 3: "1890–1920", 4: "1898–1919", 5: "1920–1929", 6: "1929–1941", 7: "1939–1945",
         8: "1945–1991", 9: "1954–1968", 10: "1970–1991", 11: "1990–Today"}
BTN = f"display:inline-block;padding:12px 20px;margin:6px 8px 6px 0;border-radius:6px;font-weight:bold;text-decoration:none;"
B1, B2 = BTN + f"background-color:{NAVY};color:#ffffff;", BTN + f"background-color:{GOLD};color:{NAVY};"
MODS = "$CANVAS_COURSE_REFERENCE$/modules"


def wrap(body):
    return f'<div style="max-width:1000px;font-family:Verdana,\'Open Sans\',Arial,sans-serif;line-height:1.6;color:{INK};">{body}{back()}</div>'


def back():
    return f'<p style="margin-top:32px;border-top:2px solid {TEAL};padding-top:16px;"><a style="{B1}" href="{MODS}">← Back to Modules</a></p>'


class Course:
    def __init__(self):
        self.files, self.res, self.mods, self.quizzes, self.assets = {}, [], [], [], {}
        self.units = {}
        for r in csv.DictReader(open(ROOT / "staar/statewide/units.csv")):
            n, t = r["Unit"].split(". ", 1)
            d = next((ROOT / "units").glob(f"{int(n):02d}-*"))
            self.units[int(n)] = dict(n=int(n), title=t, dir=d, lessons=[])
        for r in csv.DictReader(open(ROOT / "course/lessons.csv")):
            self.units[int(r["Unit"])]["lessons"].append(r["Teaching focus"])

    def asset(self, path, served):
        if served not in self.assets:
            i = gid("file", served); self.assets[served] = i
            self.files[f"web_resources/{served}"] = pathlib.Path(path).read_bytes()
            self.res.append(f'<resource identifier="{i}" type="webcontent" href="web_resources/{E(served)}"><file href="web_resources/{E(served)}"/></resource>')
        return f"$IMS-CC-FILEBASE$/{served}"

    def page(self, slug, title, body, front=False):
        i = gid("page", slug)
        head = (f'<html>\n<head>\n<meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>\n<title>{E(title)}</title>\n'
                f'<meta name="identifier" content="{i}"/>\n<meta name="editing_roles" content="teachers"/>\n'
                f'<meta name="workflow_state" content="{"active" if front else "unpublished"}"/>\n'
                + ('<meta name="front_page" content="true"/>\n' if front else "") + "</head>\n<body>\n")
        self.files[f"wiki_content/{slug}.html"] = (head + (body if front else wrap(body)) + "\n</body>\n</html>").encode()
        self.res.append(f'<resource identifier="{i}" type="webcontent" href="wiki_content/{slug}.html"><file href="wiki_content/{slug}.html"/></resource>')
        return ("WikiPage", title, i)

    def quiz(self, seed, title, desc, items):
        i = gid(seed); xml, pts = assessment(title, items, seed)
        for name, path in images(items).items(): self.asset(path, f"quiz/{name}")
        self.files[f"{i}/assessment_qti.xml"] = xml.encode()
        self.files[f"non_cc_assessments/{i}.xml.qti"] = xml.encode()
        self.files[f"{i}/assessment_meta.xml"] = meta(title, desc, seed, pts, True, gid("practice group")).encode()
        self.res.append(f'<resource identifier="{i}" type="imsqti_xmlv1p2/imscc_xmlv1p1/assessment"><file href="{i}/assessment_qti.xml"/><dependency identifierref="{i}_meta"/></resource>'
                        f'<resource identifier="{i}_meta" type="associatedcontent/imscc_xmlv1p1/learning-application-resource" href="{i}/assessment_meta.xml">'
                        f'<file href="{i}/assessment_meta.xml"/><file href="non_cc_assessments/{i}.xml.qti"/></resource>')
        self.quizzes.append((title, len(items)))
        return ("Quizzes::Quiz", title, i)

    def module(self, key, title, items):
        self.mods.append((gid("module", key), title, items))


def slides_html(u, img):
    out, first = [], True
    for l in (u["dir"] / "slides.md").read_text().splitlines():
        l = l.strip()
        if not l or l.startswith("# "): continue
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", E(l)).replace("\\n", "<br>")
        if l.startswith("## "): out.append(f'<h2 style="color:{TEAL};font-size:1.3em;margin-top:28px;">Slide {E(l[3:])}</h2>')
        elif l.startswith("- "): out.append(f"<p style='margin:4px 0 4px 20px;'>{t[2:]}</p>")
        else: out.append(f"<p>{t}</p>")
    return "".join(out)


def staar_items(n):
    """Rates come from the statewide CSV. Reasoning comes from staar.txt, written after reading the TEA rationale."""
    f = next((ROOT / "units").glob(f"{n:02d}-*")) / "staar.txt"
    notes = {}
    if f.exists():
        cur = None
        for l in f.read_text().splitlines():
            if l.startswith("= "): cur = notes.setdefault(l[2:].strip(), {})
            elif ":" in l and cur is not None:
                k, v = l.split(":", 1); cur[k.strip()] = v.strip()
    rows = [r for r in csv.DictReader(open(ROOT / "staar/statewide/five-per-unit.csv")) if r["Unit"] == str(n)]
    return rows, notes


def staar_page(n, title):
    rows, notes = staar_items(n)
    th = f'style="text-align:left;padding:10px;background-color:{NAVY};color:#ffffff;" scope="col"'
    td = 'style="text-align:left;padding:10px;border-bottom:1px solid #b8c4d0;"'
    b = [f'<p>These five released STAAR questions had the lowest full-credit rates in this unit from 2023 to 2026. A low rate means the question was hard for students across Texas.</p>'
         f'<div style="overflow-x:auto;"><table style="border-collapse:collapse;width:100%;"><caption style="text-align:left;font-weight:bold;padding:8px 0;">Statewide results, spring STAAR</caption><thead><tr>'
         + "".join(f"<th {th}>{h}</th>" for h in ("Question", "Topic", "TEKS", "Format", "Full credit", "Partial credit", "No credit")) + "</tr></thead><tbody>"]
    for r in rows:
        b.append(f'<tr><th scope="row" {td}><a href="{E(r["URL"])}" target="_blank" rel="noopener">{r["TEA link"]}</a></th>'
                 + "".join(f"<td {td}>{E(r[k])}</td>" for k in ("Focus", "TEKS", "Format", "Full", "Partial", "Zero")) + "</tr>")
    b.append("</tbody></table></div><p><small>Rates are rounded statewide percentages that include retesters. No credit is estimated from the other two columns. These figures are not passing rates.</small></p>")
    for k, r in enumerate(rows, 1):
        x = notes.get(r["TEA link"], {})
        b.append(f'<h2 style="color:{TEAL};margin-top:32px;">{k}. {E(r["Focus"])}</h2><p><a style="{B2}" href="{E(r["URL"])}" target="_blank" rel="noopener">Open {r["TEA link"]} with TEA’s explanation</a></p>')
        for lab, key in (("What the question asks", "asks"), ("Answer", "answer"), ("Why it works", "why"), ("A possible mix-up", "mixup"), ("Strategy", "strategy")):
            if x.get(key): b.append(f"<p><strong>{lab}.</strong> {E(x[key])}</p>")
    b.append(f'<p style="margin-top:24px;"><small>Released questions and official rationales belong to the Texas Education Agency. The notes on this page are a classroom summary based on TEA’s published rationales. Open the released test to read each full question. “Possible mix-up” notes are teaching guesses, because the state does not report why students chose each answer.</small></p>')
    return "".join(b), len([r for r in rows if notes.get(r["TEA link"])])


def sessions():
    import tempfile
    out, cur, q = [], None, []
    for l in (ROOT / "review/sessions.txt").read_text().splitlines():
        if l.startswith("= "):
            n, t, u = [x.strip() for x in l[2:].split("|")]
            cur = dict(n=int(n), title=t, units=[int(x) for x in u.split(",")], pairs=[], q=[]); out.append(cur)
        elif l.startswith("intro:"): cur["intro"] = l[6:].strip()
        elif l.startswith("pair:"): cur["pairs"].append([x.strip() for x in l[5:].split("|")])
        else: cur["q"].append(l)
    for s in out:
        with tempfile.NamedTemporaryFile("w+", suffix=".txt", dir=ROOT / "review") as f:  # beside quiz-images
            f.write("\n".join(s["q"])); f.flush(); s["items"] = parse(f.name)
    return out


def build():
    c = Course(); covered = 0
    prac = "Practice as many times as you like. Explanations appear after you submit. These are original practice questions, not released STAAR questions."
    tiles = []
    for n, u in c.units.items():
        s, p, d = f"unit-{n}", f"unit-{n:02d}", u["dir"]
        pdf = next(d.glob("Unit_*.pdf")); pptx = next(iter(d.glob("Unit_*.pptx")), None)
        hero = c.asset(ROOT / f"course/home/unit-{n:02d}.jpg", f"home/unit-{n:02d}.jpg")
        pdfl = c.asset(pdf, f"{p}/{pdf.name}")
        cmp_, cmpdf = c.asset(d / "concept-map.png", f"{p}/concept-map.png"), c.asset(d / "concept-map.pdf", f"{p}/concept-map.pdf")
        les = "".join(f"<li>{E(x)}</li>" for x in u["lessons"])
        pres = c.page(f"{s}-presentation", f"Unit {n} Presentation",
            f'<p style="font-size:1.1em;">{E(u["title"])}, {YEARS[n]}</p><p><img src="{hero}" alt="" style="max-width:100%;width:520px;height:auto;border-radius:8px;"/></p>'
            f'<p><a style="{B2}" href="{pdfl}">Open the slides (PDF)</a><a style="{B1}" href="$WIKI_REFERENCE$/pages/{s}-slide-text">Read the slides as text</a></p>'
            f'<p>The PDF opens without a Canva account. The text version works with screen readers and translation tools.</p><h2 style="color:{TEAL};">Lessons</h2><ol>{les}</ol>')
        txt = c.page(f"{s}-slide-text", f"Unit {n} Slides as Text", slides_html(u, None))
        import yaml; from source import cmap
        m = yaml.safe_load((d / "concept-map.yaml").read_text()) if (d / "concept-map.yaml").exists() else cmap(d / "concept-map.txt")
        cm = c.page(f"{s}-concept-map", f"Unit {n} Completed Concept Map",
            f'<p>Follow each arrow and read the label aloud. Each path should make a sentence.</p><p><a href="{cmp_}"><img src="{cmp_}" alt="{E(m["alt"], quote=True)}" style="max-width:100%;height:auto;border:1px solid #b8c4d0;"/></a></p>'
            f'<p><a style="{B2}" href="{cmpdf}">Open or print the map (PDF)</a></p>' + (d / "concept-map-text.html").read_text())
        body, k = staar_page(n, u["title"]); covered += k
        st = c.page(f"{s}-five-staar-questions", f"Unit {n} Five STAAR Questions", body)
        qz = c.quiz(f"practice-{n}", f"Unit {n} Practice. {u['title']}", prac, parse(d / "practice.txt"))
        c.module(f"unit{n}", f"Unit {n}. {u['title']}", [pres, ("Attachment", f"Unit {n} Slides (PDF)", c.assets[f"{p}/{pdf.name}"]), txt, cm, st, qz])
        tiles.append((gid("module", f"unit{n}"), hero, f"Unit {n} · {YEARS[n]}", u["title"], f"{len(u['lessons'])} lessons"))
        if pptx: u["pptx"] = c.asset(pptx, f"teacher/{pptx.name}")
    rv = []
    items = list(csv.DictReader(open(ROOT / "staar/statewide/items.csv")))
    for s in sessions():
        it = [r for r in items if int(r["Unit"]) in s["units"]]
        it.sort(key=lambda r: int(r["Full"].rstrip("%")))
        pick = it[:6]
        maps = "".join(f'<li><a href="$WIKI_REFERENCE$/pages/unit-{x}-concept-map">Unit {x}. {E(c.units[x]["title"])}</a></li>' for x in s["units"])
        body = (f'<p>{E(s["intro"])}</p><h2 style="color:{TEAL};">1. Recall first</h2><p>Set a timer for four minutes. On paper, write everything you remember about these units. Then open the maps and add what you missed in a different color.</p><ul>{maps}</ul>'
                f'<h2 style="color:{TEAL};">2. Tell them apart</h2><dl>' + "".join(f'<dt style="font-weight:bold;">{E(a)}</dt><dd style="margin:0 0 10px 20px;">{E(b)}</dd>' for a, b in s["pairs"]) + "</dl>"
                f'<h2 style="color:{TEAL};">3. Try hard released questions</h2><p>Cover the explanation. Answer first, then compare your reasoning with TEA’s.</p><ul>'
                + "".join(f'<li><a href="{E(r["URL"])}" target="_blank" rel="noopener">{r["TEA link"]}</a>, TEKS {r["TEKS"]}, {r["Format"].lower()}. Full credit statewide was {r["Full"]}.</li>' for r in pick)
                + f'</ul><h2 style="color:{TEAL};">4. Check yourself</h2><p>Take the Session {s["n"]} practice quiz, the next item in this module. For each miss, write whether it was a content gap, a source misread or an incomplete response.</p>')
        rv += [c.page(f"review-session-{s['n']}", f"Review Session {s['n']}. {s['title']}", body),
               c.quiz(f"review-{s['n']}", f"Review Session {s['n']} Practice", prac, s["items"])]
    c.module("review", "STAAR Review. Eight Sessions", rv)
    c.asset(ROOT / "course/home/review.jpg", "home/review.jpg"); c.asset(ROOT / "course/home/banner.jpg", "home/banner.jpg")
    tiles.append((gid("module", "review"), "$IMS-CC-FILEBASE$/home/review.jpg", "Exam prep", "STAAR Review", "8 sessions"))
    guide = (ROOT / "course/teacher-guide.html").read_text() + "<h2>Editable presentations</h2><ul>" + "".join(
        f'<li><a href="{u["pptx"]}">Unit {n}. {E(u["title"])} (PowerPoint)</a></li>' if u.get("pptx") else f"<li>Unit {n}. The approved deck’s source is ColdWar.zip in the project repository.</li>" for n, u in c.units.items()) + "</ul>"
    tp, meets = [c.page("teacher-guide", "Teacher Guide", guide)], 0
    for n, u in c.units.items():
        b, k = lesson_plans.unit(u["dir"], u["lessons"]); meets += k
        tp.append(c.page(f"unit-{n}-lesson-plans", f"Unit {n} Lesson Plans", b))
    c.module("teacher", "Teacher Resources (keep unpublished)", tp)
    # Homepage: flex tiles with inline styles only. No scripts, because Canvas removes them.
    tile = "".join(
        f'<div style="flex:1 1 280px;max-width:420px;margin:10px;background-color:#ffffff;border:1px solid #b8c4d0;border-radius:10px;overflow:hidden;">'
        f'<a style="text-decoration:none;color:{INK};display:block;" href="$CANVAS_OBJECT_REFERENCE$/modules/{i}"><img src="{im}" alt="" style="width:100%;height:auto;display:block;"/>'
        f'<span style="display:block;padding:14px 16px 18px;"><span style="display:block;color:{TEAL};font-weight:bold;font-size:0.85em;">{E(k)}</span>'
        f'<span style="display:block;font-size:1.2em;font-weight:bold;line-height:1.3;">{E(t)}</span><span style="display:block;font-size:0.9em;">{l}</span></span></a></div>' for i, im, k, t, l in tiles)
    credits = (ROOT / "course/home/credits.html").read_text()
    home = (f'<div style="font-family:Verdana,\'Open Sans\',Arial,sans-serif;line-height:1.6;color:{INK};"><div style="background-color:{NAVY};color:#ffffff;border-radius:12px;overflow:hidden;">'
            f'<img src="$IMS-CC-FILEBASE$/home/banner.jpg" alt="A vast crowd fills the National Mall during the March on Washington in 1963." style="width:100%;height:auto;display:block;"/>'
            f'<div style="padding:24px 28px 30px;"><p style="color:{GOLD};font-weight:bold;margin:0;">U.S. History since 1877</p><h2 style="color:#ffffff;font-size:2.2em;margin:6px 0 10px;">America in Motion</h2>'
            f'<p style="font-size:1.1em;">From steam engines to spaceflight, how did Americans change the way they lived, worked and fought for their rights?</p>'
            f'<p><a style="{B2}" href="{MODS}">Go to Modules</a></p></div></div><h2 style="color:{TEAL};margin-top:28px;">Choose a unit</h2><div style="display:flex;flex-wrap:wrap;margin:0;">{tile}</div>{credits}</div>')
    c.page("america-in-motion", "America in Motion", home, front=True)
    write(c)
    print(f"modules {len(c.mods)}, pages {sum(k.startswith('wiki_content') for k in c.files)}, quizzes {len(c.quizzes)}, files {len(c.assets)}, STAAR explanations {covered}/55, lesson plans {meets}")


def write(c):
    f = c.files; cs = "course_settings/"
    X = '<?xml version="1.0" encoding="UTF-8"?>\n'
    f[cs + "canvas_export.txt"] = b"Q: What did the panda say when he was forced out of his natural habitat?\nA: This is un-BEAR-able\n"
    f[cs + "course_settings.xml"] = (X + f'<course identifier="{gid("course")}" {XSD}><title>America in Motion. U.S. History since 1877</title><course_code>US History</course_code><license>private</license><default_view>wiki</default_view><is_public>false</is_public></course>').encode()
    f[cs + "assignment_groups.xml"] = (X + f'<assignmentGroups {XSD}><assignmentGroup identifier="{gid("practice group")}"><title>Practice</title><position>1</position><group_weight>0.0</group_weight></assignmentGroup></assignmentGroups>').encode()
    f[cs + "files_meta.xml"] = (X + f"<fileMeta {XSD}><folders><folder path=\"teacher\"><hidden>true</hidden></folder></folders><files/></fileMeta>").encode()
    mm, org = [], []
    for p, (i, t, items) in enumerate(c.mods, 1):
        mi, oi = [], []
        for k, (typ, title, ref) in enumerate(items, 1):
            ii = gid("mi", i, k)
            mi.append(f'<item identifier="{ii}"><content_type>{typ}</content_type><workflow_state>unpublished</workflow_state><title>{E(title)}</title><identifierref>{ref}</identifierref><position>{k}</position><new_tab/><indent>0</indent><link_settings_json>null</link_settings_json></item>')
            oi.append(f'<item identifier="{ii}" identifierref="{ref}"><title>{E(title)}</title></item>')
        mm.append(f'<module identifier="{i}"><title>{E(t)}</title><workflow_state>unpublished</workflow_state><position>{p}</position><require_sequential_progress>false</require_sequential_progress><locked>false</locked><items>{"".join(mi)}</items></module>')
        org.append(f'<item identifier="{i}"><title>{E(t)}</title>{"".join(oi)}</item>')
    f[cs + "module_meta.xml"] = (X + f'<modules {XSD}>{"".join(mm)}</modules>').encode()
    names = [k for k in f if k.startswith(cs)]
    sres = f'<resource identifier="{gid("settings")}" type="associatedcontent/imscc_xmlv1p1/learning-application-resource" href="course_settings/canvas_export.txt">' + "".join(f'<file href="{k}"/>' for k in names) + "</resource>"
    f["imsmanifest.xml"] = (X + f'<manifest identifier="{gid("manifest")}" xmlns="http://www.imsglobal.org/xsd/imsccv1p1/imscp_v1p1" xmlns:lom="http://ltsc.ieee.org/xsd/imsccv1p1/LOM/resource" xmlns:lomimscc="http://ltsc.ieee.org/xsd/imsccv1p1/LOM/manifest" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<metadata><schema>IMS Common Cartridge</schema><schemaversion>1.1.0</schemaversion><lomimscc:lom><lomimscc:general><lomimscc:title><lomimscc:string>America in Motion</lomimscc:string></lomimscc:title></lomimscc:general></lomimscc:lom></metadata>'
        f'<organizations><organization identifier="org_1" structure="rooted-hierarchy"><item identifier="LearningModules">{"".join(org)}</item></organization></organizations><resources>{sres}{"".join(c.res)}</resources></manifest>').encode()
    out = ROOT / "dist"; out.mkdir(exist_ok=True); path = out / "America_in_Motion_Canvas_Course.imscc"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for k in sorted(f, key=lambda k: (k != "imsmanifest.xml", k)):
            z.writestr(zipfile.ZipInfo(k, (2027, 1, 1, 0, 0, 0)), f[k], zipfile.ZIP_DEFLATED)
    print(path.name, f"{path.stat().st_size/1e6:.1f} MB")


if __name__ == "__main__":
    build()
