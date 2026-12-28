"""Read the plain-text sources teachers can edit (deck.txt and concept-map.txt).

deck.txt
  unit/title/file header lines, then
  = 1 | Meeting name | TEKS codes | source URLs separated by spaces
  * photo | Slide title        followed by  img: file | alt | caption | credit URL | license
  * text  | Slide title        two paragraphs
  * close | Slide title        two paragraphs on a navy slide
  * compare | Slide title      two "## Heading" blocks
  * choice | Slide title       a stem and "- option" lines
  * source | Slide title       src: excerpt || credit  (or an img: line), then two or three "- question" lines
  > prompt                     the bold question or takeaway on every slide
"""
import pathlib


def deck(path):
    d, m, s = {"meetings": []}, None, None
    for raw in pathlib.Path(path).read_text().splitlines():
        l = raw.strip()
        if not l or l.startswith("#!"):
            continue
        if l.startswith("= "):
            n, name, teks, src = [x.strip() for x in l[2:].split("|")]
            m = {"n": int(n), "name": name, "teks": teks, "sources": src.split(), "slides": []}
            d["meetings"].append(m); s = None
        elif l.startswith("* "):
            kind, title = [x.strip() for x in l[2:].split("|", 1)]
            s = {"kind": kind, "title": title, "_p": [], "cols": [], "options": []}
            m["slides"].append(s)
        elif s is None:
            k, v = l.split(":", 1); d[k.strip()] = v.strip()
        elif l.startswith("img:"):
            f = [x.strip() for x in l[4:].split("|")] + ["", ""]
            s["img"] = dict(zip(("file", "alt", "caption", "url", "license"), f))
        elif l.startswith("src:"):
            s["src"] = [x.strip() for x in l[4:].split("||")]
        elif l.startswith("> "):
            s["prompt"] = l[2:]
        elif l.startswith("## "):
            s["cols"].append([l[3:], ""])
        elif l.startswith("- "):
            s["options"].append(l[2:])
        elif s["kind"] == "compare":
            s["cols"][-1][1] = (s["cols"][-1][1] + " " + l).strip()
        else:
            s["_p"].append(l)
    d["unit"] = int(d["unit"])
    for m in d["meetings"]:
        for s in m["slides"]:
            p = s.pop("_p")
            where = f"{d['unit']}.{m['n']} {s['title']}"
            assert s.get("prompt"), "no prompt: " + where
            if s["kind"] == "photo":
                assert s.get("img") and p, "photo needs img and body: " + where
                s["body"] = " ".join(p)
            elif s["kind"] in ("text", "close"):
                assert len(p) == 2, f"{len(p)} paragraphs: " + where
                s["body"] = p
            elif s["kind"] == "choice":
                assert len(s["options"]) in (2, 3, 4), "options: " + where
                s["stem"] = " ".join(p)
            elif s["kind"] == "source":
                assert len(s["options"]) in (2, 3) and bool(s.get("img")) != bool(s.get("src")), "source: " + where
            elif s["kind"] == "compare":
                assert len(s["cols"]) == 2, "columns: " + where
    return d


def plans(path):
    """Lesson plans. '= N' starts a meeting. 'a:' lines give a sample answer for each slide in order. 'mixup:' names a
    likely confusion. Unit 8 also has 'do:' lines with an activity for each slide, plus 'src:' (excerpt || credit) and 'ask:' lines because its deck stays at 40 slides."""
    out = []
    for l in pathlib.Path(path).read_text().splitlines():
        l = l.strip()
        if l.startswith("="): out.append({"n": int(l[1:]), "a": [], "do": [], "ask": []})
        elif l:
            k, v = l.split(":", 1); v = v.strip()
            if k in ("a", "do", "ask"): out[-1][k].append(v)
            else: out[-1][k] = [x.strip() for x in v.split("||")] if k == "src" else v
    return out


def cmap(path):
    """key: value lines, then 'band ROW | label', 'node id COL,ROW | title | detail' and 'link a > b | label'."""
    m = {"bands": [], "nodes": [], "links": []}
    for raw in pathlib.Path(path).read_text().splitlines():
        l = raw.strip()
        if not l:
            continue
        p = [x.strip() for x in l.split("|")]
        w = p[0].split()
        if w[0] == "band":
            m["bands"].append({"row": int(w[1]), "label": p[1]})
        elif w[0] in ("node", "home"):
            c, r = w[2].split(",")
            n = {"id": w[1], "col": int(c), "row": int(r), "title": p[1], "detail": p[2]}
            if w[0] == "home": n["kind"] = "home"
            m["nodes"].append(n)
        elif w[0] == "link":
            m["links"].append({"from": w[1], "to": w[3], "label": p[1]})
        else:
            k, v = l.split(":", 1); m[k.strip()] = v.strip()
    m["unit"] = int(m["unit"])
    return m
