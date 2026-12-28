"""Render a completed concept map from units/<unit>/concept-map.yaml or concept-map.txt.

Outputs concept-map.svg, .png, .pdf and concept-map.html (map plus text equivalent).
Usage: python3 build/concept_map.py units/08-cold-war
The map is a grid. Links join neighbouring cells, so every label sits in a clear gap.
"""
import sys, html, subprocess, json, pathlib, yaml
from source import cmap

NAVY, GOLD, TEAL, PALE, SAND = "#0D1B2A", "#FFCE76", "#00645E", "#EAF4F3", "#FFF6E3"
CW, GX, X0 = 380, 104, 40          # cell width, horizontal gap, left margin
LH, PAD = 22, 14                    # line height, box padding
FONT = "Verdana, 'DejaVu Sans', 'Open Sans', sans-serif"


def wrap(text, width, size, bold=False):
    """Greedy wrap using conservative Verdana average widths."""
    per = size * (0.66 if bold else 0.585)
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if len(t) * per > width and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + [cur]


def box_height(n):
    return PAD * 2 + LH * (len(n["_t"]) + len(n["_d"])) + 2


def text(x, y, lines, size, color, weight=400, anchor="start", lh=LH):
    return "".join(
        f'<text x="{x}" y="{y + i * lh}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{html.escape(l)}</text>' for i, l in enumerate(lines))


def build(unit):
    unit = pathlib.Path(unit)
    y = unit / "concept-map.yaml"
    m = yaml.safe_load(y.read_text()) if y.exists() else cmap(unit / "concept-map.txt")
    nodes = {n["id"]: n for n in m["nodes"]}
    # An unquoted comma inside a YAML flow mapping silently truncates text, so reject stray keys.
    assert all(set(l) == {"from", "to", "label"} for l in m["links"]), "quote link labels that contain commas"
    assert all(set(n) <= {"id", "col", "row", "title", "detail", "kind"} for n in m["nodes"]), "quote node text that contains commas"
    cols = max(n["col"] for n in nodes.values()) + 1
    rows = max(n["row"] for n in nodes.values()) + 1
    W = X0 * 2 + cols * CW + (cols - 1) * GX
    for n in nodes.values():
        n["_t"] = wrap(n["title"], CW - 2 * PAD, 17, True)
        n["_d"] = wrap(n["detail"], CW - 2 * PAD, 15)
    bands = {b["row"]: b["label"] for b in m.get("bands", [])}
    qlines = wrap(m["question"], W - 200, 28, True)
    qh = 40 + 36 * len(qlines)
    ytop, y = {}, 30 + qh + 78
    rowh = {r: max(box_height(n) for n in nodes.values() if n["row"] == r) for r in range(rows)}
    for r in range(rows):
        if r in bands and r > 0:
            y += 84
        ytop[r] = y
        y += rowh[r] + 66
    H = y - 66 + 74
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="{FONT}" role="img" aria-labelledby="t d"><title id="t">{html.escape(m["title"])}</title>'
         f'<desc id="d">{html.escape(m["alt"])}</desc><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" '
         f'markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{TEAL}"/></marker></defs>'
         f'<rect width="{W}" height="{H}" fill="#fff"/>']
    s.append(f'<rect x="{X0}" y="30" width="{W-2*X0}" height="{qh}" rx="12" fill="{NAVY}"/>')
    s.append(text(W / 2, 30 + 44, qlines, 28, "#fff", 700, "middle", 36))
    cx = lambda n: X0 + n["col"] * (CW + GX) + CW / 2
    left = lambda n: X0 + n["col"] * (CW + GX)

    def label(x, y, t, width, anchor="middle"):
        ls = wrap(t, width, 13, True)
        y0 = y - (len(ls) - 1) * 8 + 5
        w = max(len(l) for l in ls) * 8.7 + 10
        bx = x - w / 2 if anchor == "middle" else x - 5
        return (f'<rect x="{bx}" y="{y0-15}" width="{w}" height="{len(ls)*16+6}" fill="#fff"/>'
                + text(x, y0, ls, 13, TEAL, 700, anchor, 16))

    line = lambda x1, y1, x2, y2, mk=True: (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{TEAL}" '
                                            f'stroke-width="2.5"{" marker-end=" + chr(34) + "url(#a)" + chr(34) if mk else ""}/>')
    for l in m["links"]:
        b = nodes[l["to"]]
        if l["from"] == "question":
            s.append(line(cx(b), 30 + qh, cx(b), ytop[b["row"]] - 2))
            s.append(label(cx(b), (30 + qh + ytop[b["row"]]) / 2 - 4, l["label"], CW - 40))
            continue
        a = nodes[l["from"]]
        if a["col"] == b["col"]:
            assert b["row"] == a["row"] + 1, f"non-adjacent link {l}"
            y1, y2 = ytop[a["row"]] + rowh[a["row"]], ytop[b["row"]]
            cross = b["row"] in bands and b["row"] > 0
            s.append(line(cx(a), y1, cx(b), y2 - 2)); s.append(label(cx(a), y1 + 42 if cross else (y1 + y2) / 2 - 3, l["label"], CW - 20))
        else:
            assert a["row"] == b["row"] and abs(a["col"] - b["col"]) == 1, f"non-adjacent link {l}"
            fwd = b["col"] > a["col"]
            x1 = left(a) + (CW if fwd else 0); x2 = left(b) + (0 if fwd else CW)
            ym = ytop[a["row"]] + rowh[a["row"]] / 2
            ls = wrap(l["label"], GX - 8, 13, True)
            s.append(line(x1, ym, x2 + (-2 if fwd else 2), ym))
            s.append(text((x1 + x2) / 2, ym - 12 - 16 * (len(ls) - 1), ls, 13, TEAL, 700, "middle", 16))
    for r, t in bands.items():
        yb = ytop[r] - (50 if r else 0)
        if r:
            s.append(f'<rect x="{X0}" y="{yb-17}" width="{W-2*X0}" height="28" fill="{GOLD}"/>')
            s.append(text(X0 + 12, yb + 3, [t], 15, NAVY, 700))
    for n in nodes.values():
        x, y, h = left(n), ytop[n["row"]], rowh[n["row"]]
        fill = SAND if n.get("kind") == "home" else PALE
        s.append(f'<rect x="{x}" y="{y}" width="{CW}" height="{h}" rx="9" fill="{fill}" stroke="{NAVY}" stroke-width="1.6"/>')
        s.append(text(x + PAD, y + PAD + 16, n["_t"], 17, NAVY, 700))
        s.append(text(x + PAD, y + PAD + 16 + LH * len(n["_t"]) + 2, n["_d"], 15, NAVY))
    s.append(text(X0, H - 28, [f'America in Motion  /  Unit {m["unit"]}  /  Completed concept map'], 14, NAVY, 700))
    s.append("</svg>")
    linked = {i for l in m["links"] for i in (l["from"], l["to"])}
    if set(nodes) - linked: print("  unlinked:", set(nodes) - linked)
    svg = "".join(s)
    (unit / "concept-map.svg").write_text(svg)
    out = ["<h2>Text version of the map</h2>", f"<p><strong>Organizing question.</strong> {html.escape(m['question'])}</p>",
           "<h3>Ideas on the map</h3><ul>"]
    out += [f"<li><strong>{html.escape(n['title'])}.</strong> {html.escape(n['detail'])}</li>" for n in m["nodes"]]
    out.append("</ul><h3>How the ideas connect</h3><ul>")
    name = lambda i: "Organizing question" if i == "question" else nodes[i]["title"]
    out += [f"<li>{html.escape(name(l['from']))} → <em>{html.escape(l['label'])}</em> → {html.escape(name(l['to']))}</li>" for l in m["links"]]
    out.append(f"</ul><h3>Putting it together</h3><p>{html.escape(m['synthesis'])}</p>")
    body = "".join(out)
    (unit / "concept-map-text.html").write_text(body)
    js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();
const p=await b.newPage({{viewport:{{width:{W},height:{int(H)}}},deviceScaleFactor:1.5}});
await p.setContent({json.dumps('<body style="margin:0">'+svg)});
await p.screenshot({{path:{json.dumps(str(unit/'concept-map.png'))}}});
await p.pdf({{path:{json.dumps(str(unit/'concept-map.pdf'))},width:'{W}px',height:'{int(H)+1}px',printBackground:true,pageRanges:'1'}});
await b.close()}})()"""
    subprocess.run(["node", "-e", js], check=True)
    print(unit.name, "map", W, "x", int(H), len(nodes), "nodes", len(m["links"]), "links")


for u in sys.argv[1:]:
    build(u)
