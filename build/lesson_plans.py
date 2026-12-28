"""Teacher lesson-plan pages, one per unit. Each meeting adds up to 45 minutes of instruction.

The minutes and activities come from the kind of slide. Sample answers come from units/NN-*/lesson-plans.txt.
"""
import html, pathlib, re
from source import deck, plans
E = html.escape
PLAN = {  # kind: (minutes, what students do)
    "photo": (6, "Look for one minute and write two details. Compare with a partner. Answer the bold question."),
    "text": (8, "Read and discuss the first idea. Write a one-sentence summary. Do the same with the second idea. Partners answer the bold question."),
    "compare": (8, "Take one column at a time. Name one likeness and one difference. Partners answer the bold question with a fact."),
    "source": (10, "Hear the source read aloud once, or study the image for one minute. Reread and mark evidence for each numbered question. Discuss with a partner, then answer the bold question."),
    "choice": (5, "Choose an answer on paper. Defend it to a partner. Vote again before the answer is shown."),
    "close": (5, "Write an answer in two sentences. Trade with a partner, who checks for one accurate fact."),
}
U8 = 7  # minutes for each of the five slides, plus ten for the source reading
TH = 'scope="col" style="text-align:left;padding:8px;background-color:#0D1B2A;color:#ffffff;"'
TD = 'style="text-align:left;padding:8px;border-bottom:1px solid #b8c4d0;vertical-align:top;"'


def unit(d, lessons):
    ps = plans(d / "lesson-plans.txt"); n = int(d.name[:2]); out = []
    if (d / "deck.txt").exists():
        meets, k = [], 0
        for m in deck(d / "deck.txt")["meetings"]:
            rows = []
            for s in m["slides"]:
                k += 1; rows.append((k, s["title"], *PLAN[s["kind"]]))
            meets.append((m["name"], m["teks"], rows))
    else:  # Unit 8 keeps its approved 40 slides
        t = re.findall(r"^## (\d+)\. (.+)$", (d / "slides.md").read_text(), re.M)
        assert len(t) == 40
        meets = [(l, "", [(int(a), b, U8, w) for (a, b), w in zip(t[i * 5:i * 5 + 5], ps[i]["do"])]) for i, l in enumerate(lessons)]
    assert len(meets) == len(ps)
    for i, ((name, teks, rows), p) in enumerate(zip(meets, ps), 1):
        assert len(rows) == len(p["a"]), f"{d.name} meeting {i}"
        extra = "src" in p; total = sum(r[2] for r in rows) + (10 if extra else 0); assert total == 45, (d.name, i, total)
        out.append(f'<h2 style="color:#00645E;margin-top:32px;">Meeting {i}. {E(name)}</h2><p>{"TEKS " + E(teks) + ". " if teks else ""}Slides {rows[0][0]} to {rows[-1][0]}. {total} minutes.</p>')
        body = "".join(f'<tr><th scope="row" {TD}>{a}. {E(b)}</th><td {TD}>{c}</td><td {TD}>{E(w)}</td><td {TD}>{E(x)}</td></tr>' for (a, b, c, w), x in zip(rows, p["a"]))
        if extra: body += f'<tr><th scope="row" {TD}>Read the source below</th><td {TD}>10</td><td {TD}>{E(PLAN["source"][1].replace(", or study the image for one minute", "").replace("each numbered question", "each question").replace(", then answer the bold question", ""))}</td><td {TD}>Accept answers that quote the source.</td></tr>'
        out.append(f'<div style="overflow-x:auto;"><table style="border-collapse:collapse;width:100%;"><caption style="text-align:left;font-weight:bold;">Plan for meeting {i}</caption><thead><tr>'
                   + "".join(f"<th {TH}>{h}</th>" for h in ("Slide", "Minutes", "What students do", "Sample answer")) + f"</tr></thead><tbody>{body}</tbody></table></div>")
        if extra:
            out.append(f'<h3>Source to project or read aloud</h3><blockquote style="border:1px solid #102844;padding:12px 16px;"><p>{E(p["src"][0])}</p><p>{E(p["src"][1])}</p></blockquote><ol>' + "".join(f"<li>{E(a)}</li>" for a in p["ask"]) + "</ol>")
        out.append(f"<p><strong>Watch for this mix-up.</strong> {E(p['mixup'])}</p>")
    return "<p>Each meeting plans 45 minutes of instruction. The rest of the block stays open for assessment interviews. Sample answers show one good response. Accept others that use accurate evidence.</p>" + "".join(out), len(meets)
