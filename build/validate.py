"""Local checks on the Canvas package. A pass here is not a verified Canvas import."""
import collections, csv, pathlib, re, sys, zipfile
from bs4 import BeautifulSoup
from lxml import etree
from pptx import Presentation
from source import deck as read_deck
ROOT = pathlib.Path(__file__).resolve().parent.parent
bad = []; ok = lambda c, m: bad.append(m) if not c else None
z = zipfile.ZipFile(ROOT / "dist/America_in_Motion_Canvas_Course.imscc"); names = set(z.namelist())
ok(z.testzip() is None, "zip damaged")
for n in names:
    if n.endswith((".xml", ".qti")): etree.fromstring(z.read(n))
m = etree.fromstring(z.read("imsmanifest.xml")); q = lambda t: "{http://www.imsglobal.org/xsd/imsccv1p1/imscp_v1p1}" + t
res = {r.get("identifier"): r for r in m.iter(q("resource"))}
ids = [x.get("identifier") for x in m.iter() if x.get("identifier")]
ok(len(ids) == len(set(ids)), "duplicate manifest identifiers")
listed = {f.get("href") for f in m.iter(q("file"))}
ok(listed <= names, f"listed but absent {listed - names}"); ok(names - listed == {"imsmanifest.xml"}, f"unlisted {names - listed - {'imsmanifest.xml'}}")
for x in m.iter(q("item"), q("dependency")):
    r = x.get("identifierref"); ok(r is None or r in res, f"dangling {r}")
cc = "{http://canvas.instructure.com/xsd/cccv1p0}"
mm = etree.fromstring(z.read("course_settings/module_meta.xml")); modids = {x.get("identifier") for x in mm.iter(cc + "module")}
for x in mm.iter(cc + "identifierref"): ok(x.text in res, f"module item target {x.text}")
order = [x.findtext(cc + "title") for x in mm.iter(cc + "module")]
ok([t.split(".")[0] for t in order[:11]] == [f"Unit {i}" for i in range(1, 12)], "units out of order")
imgs = 0
for n in names:
    if not n.startswith("wiki_content/"): continue
    s = BeautifulSoup(z.read(n), "lxml"); slug = n[13:-5]
    ok(not s(["script", "style", "iframe"]), f"{slug}: element Canvas strips")
    ok(slug == "america-in-motion" or "Back to Modules" in s.text, f"{slug}: no way back")
    for i in s("img"): imgs += 1; ok(i.has_attr("alt"), f"{slug}: image without alt")
    for t in s("table"): ok(t.find("caption") and t.find("th", scope="col"), f"{slug}: table headers")
    lv = [int(h.name[1]) for h in s(re.compile("^h[1-6]$"))]
    ok(all(b - a <= 1 for a, b in zip([1] + lv, lv)), f"{slug}: heading level skipped {lv}")
    for a in s(["a", "img"]):
        u = a.get("href") or a.get("src") or ""
        if u.startswith("$IMS-CC-FILEBASE$/"): ok("web_resources/" + u[18:] in names, f"{slug}: {u}")
        elif u.startswith("$WIKI_REFERENCE$/pages/"): ok(f"wiki_content/{u[23:]}.html" in names, f"{slug}: {u}")
        elif u.startswith("$CANVAS_OBJECT_REFERENCE$/modules/"): ok(u.rsplit("/", 1)[1] in modids, f"{slug}: {u}")
        else: ok(u == "$CANVAS_COURSE_REFERENCE$/modules" or u.startswith("https://"), f"{slug}: odd link {u}")
        ok(a.name != "a" or a.get_text(strip=True) or a.find("img"), f"{slug}: empty link")
private = re.compile(r"rockwall|[\w.]+@[\w.]+\.(?:org|com|edu)|canva\.com/design|drive\.google|docs\.google", re.I)
for n in names:
    if not n.endswith((".jpg", ".png", ".pdf", ".pptx")): ok(not private.search(z.read(n).decode("utf8", "ignore")), f"private text in {n}")
# Secure items must never reach the public package.
secure = [l.split("|", 1)[1].strip()[:60] for f in (ROOT / "private/tests").glob("*.txt") for l in f.read_text().splitlines() if l.startswith("@")]
blob = b"".join(z.read(n) for n in names if n.endswith((".xml", ".qti", ".html"))).decode("utf8", "ignore")
ok(not any(s in blob for s in secure), "secure item found in package")
teks = collections.defaultdict(set)
for f in (ROOT / "units").glob("*/deck.txt"):
    d = read_deck(f)
    for k in d["meetings"]:
        ok(len(k["slides"]) == 6 and sum(x["kind"] == "source" for x in k["slides"]) == 1, f"{f.parent.name} meeting {k['n']} slide count")
        for t in k["teks"].split(","): teks[t.strip()].add(f"{d['unit']}.{k['n']}")
    ps = Presentation(next(f.parent.glob("*.pptx")))
    for i, s in enumerate(ps.slides, 1):
        ok(s.shapes.title.text_frame.text.strip(), f"{f.parent.name} slide {i} title")
        for p in s.shapes:
            if p.shape_type == 13: ok(p._element.nvPicPr.cNvPr.get("descr"), f"{f.parent.name} slide {i} alt")
        ok(not private.search(s.notes_slide.notes_text_frame.text), f"{f.parent.name} slide {i} notes")
for t in "8A 28B 8C 8D 8B 24A 24B 28D 17B 17C 2B 27A 27B 8E 19A 8F 20A 22B 23B 10A".split(): teks[t].add("8")
aud = BeautifulSoup((ROOT / "course/TEKS.html").read_text(), "lxml"); want = {}
for tr in aud.find_all("tr"):
    td = [c.get_text(" ", strip=True) for c in tr.find_all("td")]
    if len(td) == 4 and re.fullmatch(r"\d+[A-J]?", td[0]): want[td[0]] = td[2].split()
miss = [f"{t} {l}" for t, ls in want.items() for l in ls if not l.startswith("8.") and l not in teks.get(t, ())]
ok(not miss, f"TEKS audit placements missing from decks: {miss}")
les = collections.Counter(r["Unit"] for r in csv.DictReader(open(ROOT / "course/lessons.csv")))
for f in (ROOT / "units").glob("*/deck.txt"): d = read_deck(f); ok(les[str(d["unit"])] == len(d["meetings"]), f"unit {d['unit']} meetings")
photos = 0
for f in sorted((ROOT / "units").glob("*/deck.txt")):
    for m in read_deck(f)["meetings"]:
        for s in m["slides"]:
            im = s.get("img")
            if not im: continue
            photos += 1
            ok((f.parent / "images" / im["file"]).exists(), f"{f.parent.name} photograph {im['file']} is missing")
            ok(im.get("url", "").startswith("https://") and im.get("license"), f"{f.parent.name} {im['file']} needs a source record and reuse terms")
from quiz import parse
qs = {f.parent.name: parse(f) for f in sorted((ROOT / "units").glob("*/practice.txt"))}
for u, q in qs.items():
    ok(len(q) == 8, f"{u} practice count"); ok(sum(bool(x["ev"]) for x in q) >= 3, f"{u} practice needs more evidence")
    for x in q:
        ok(x["kind"] not in ("mc", "ms") or all(o in x["notes"] for o, c in x["opts"] if not c), f"{u} wrong choice without a note: {x['stem'][:50]}")
        for k, v in x["ev"]: ok(k != "img" or (v[1] and f"web_resources/quiz/{v[0]}" in names), f"{u} quiz image {v[0]}")
print(sum(map(len, qs.values())), "unit practice questions,", sum(bool(x["ev"]) for q in qs.values() for x in q), "with evidence")
print(f"{photos} slide images checked")
print(f"{len(res)} resources, {len(modids)} modules, {imgs} images, {len(want)} standards audited"); print("\n".join("FAIL " + b for b in bad) or "ALL LOCAL CHECKS PASSED"); sys.exit(bool(bad))
