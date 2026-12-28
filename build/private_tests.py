"""Build secure unit tests from private/tests into private/dist. Never commit private/."""
import csv, pathlib, sys
from quiz import parse, qti_zip, LABEL
ROOT = pathlib.Path(__file__).resolve().parent.parent
units = {int(r["Unit"].split(".")[0]): r["Unit"].split(". ", 1)[1] for r in csv.DictReader(open(ROOT / "staar/statewide/units.csv"))}
out = ROOT / "private/dist"; out.mkdir(parents=True, exist_ok=True)
key = ["<!doctype html><html lang='en'><meta charset='utf-8'><title>Secure unit test key</title><body style='font:15px/1.5 Verdana,sans-serif;max-width:800px;margin:auto'>",
       "<h1>Secure unit tests, teacher key</h1><p>Keep this file private. Do not add it to the public repository or a student page.</p>"]
for f in sorted((ROOT / "private/tests").glob("*.txt")):
    n = int(f.stem); items = parse(f); t = f"Unit {n} Test. {units[n]}"
    pts = qti_zip(out / f"Unit_{n:02d}_Secure_Test_QTI.zip", t, "Read each question carefully. You have one attempt.", items, f"secure{n}", False)
    key.append(f"<h2>{t} ({pts:g} points)</h2><ol>")
    for q in items:
        a = "; ".join([o for o, c in q["opts"] if c] + [f"[{k}] " + next(o for o, c in v if c) for k, v in q["blanks"].items()] + [f"{l} → {r}" for l, r in q["pairs"]]) or q["model"]
        key.append(f"<li><p>{q['stem']}<br><small>{LABEL[q['kind']]}, TEKS {q['teks']}</small></p><p><b>Answer.</b> {a}</p><p>{q['why']}</p></li>")
    key.append("</ol>"); print(f.name, len(items), pts)
(out / "Secure_Test_Key.html").write_text("".join(key))
