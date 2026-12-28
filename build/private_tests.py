"""Build secure unit tests from private/tests into private/dist. Never commit private/.

Writes one QTI zip per unit and Secure_Test_Review.html, a teacher key that also works as a review packet.
"""
import base64, csv, html, pathlib
from quiz import parse, qti_zip, evidence, LABEL
ROOT = pathlib.Path(__file__).resolve().parent.parent
E = html.escape
units = {int(r["Unit"].split(".")[0]): r["Unit"].split(". ", 1)[1] for r in csv.DictReader(open(ROOT / "staar/statewide/units.csv"))}
out = ROOT / "private/dist"; out.mkdir(parents=True, exist_ok=True)


def show(q):
    ev = evidence(q, "IMG:")
    for k, x in q["ev"]:
        if k == "img": ev = ev.replace("IMG:" + x[0], f"data:image/{'png' if x[0].endswith('png') else 'jpeg'};base64," + base64.b64encode((q["dir"] / x[0]).read_bytes()).decode())
    b = [ev, f"<p class=stem>{E(q['stem'])}</p>"]
    if q["opts"]:
        b.append("<ol type=A>" + "".join(f"<li{' class=ok' if c else ''}>{E(o)}{' (correct)' if c else ''}" + (f"<br><i>Possible mix-up. {E(q['notes'][o])}</i>" if o in q["notes"] else "") + "</li>" for o, c in q["opts"]) + "</ol>")
    for k, v in q["blanks"].items(): b.append(f"<p>Menu [{k}]. " + " / ".join(f"<b>{E(o)} (correct)</b>" if c else E(o) for o, c in v) + "</p>")
    if q["pairs"]: b.append("<ul>" + "".join(f"<li>{E(l)} → <b>{E(r)}</b></li>" for l, r in q["pairs"]) + "".join(f"<li>Extra choice. {E(x)}</li>" for x in q["extra"]) + "</ul>")
    if q["model"]: b.append(f"<p><b>Sample response.</b> {E(q['model'])}</p>")
    return "".join(b) + f"<p><b>Why.</b> {E(q['why'])}</p>"


doc, n_items, n_ev = [], 0, 0
for f in sorted((ROOT / "private/tests").glob("*.txt")):
    n = int(f.stem); items = parse(f); t = f"Unit {n} Test. {units[n]}"
    pts = qti_zip(out / f"Unit_{n:02d}_Secure_Test_QTI.zip", t, "Read each question carefully. You have one attempt.", items, f"secure{n}", False)
    doc.append(f"<h2>{E(t)} ({pts:g} points)</h2>")
    for i, q in enumerate(items, 1):
        n_items += 1; n_ev += bool(q["ev"])
        doc.append(f"<section><h3>{n}.{i} <small>{LABEL[q['kind']]}, TEKS {E(q['teks'])}</small></h3>{show(q)}</section>")
    print(f.name, len(items), f"{pts:g} points", sum(bool(q["ev"]) for q in items), "with evidence")
ask = ("You are reviewing original U.S. History test questions for Texas high school students. For each question, answer the question before you look at the marked answer. "
       "Then report only real problems. Look for a wrong or disputed answer, a second choice that could also be correct, a wrong choice that is too easy to rule out, "
       "a clue in the wording or length, a source that is misquoted or not needed, a standard that does not match, and wording above a tenth-grade level. "
       "List each problem by question number with a suggested fix. End with the three strongest questions and the three weakest.")
css = "body{font:14px/1.5 'DejaVu Sans',Verdana,sans-serif;max-width:800px;margin:auto;color:#102844}section{break-inside:avoid;border-top:1px solid #b8c4d0;padding:6px 0}h2{break-before:page}img{max-height:380px}.stem{font-weight:bold}.ok{font-weight:bold}i{font-style:normal;font-weight:normal;color:#00645E}small{font-weight:normal}"
(out / "Secure_Test_Review.html").write_text(
    f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Secure test review packet</title><style>{css}</style></head><body><h1>Secure unit tests. Review packet and key</h1>"
    f"<p>This file holds all {n_items} questions with answers. {n_ev} of them ask students to read an excerpt, image, chart or table. Keep it private. Do not add it to the public repository or a student page. "
    f"These are original questions, not released STAAR questions. Notes about mix-ups are teaching guesses.</p><h3>Paste this request with the file</h3><blockquote style='border:1px solid #102844;padding:10px 14px'>{ask}</blockquote>" + "".join(doc) + "</body></html>")
print(n_items, "questions,", n_ev, "with evidence")
