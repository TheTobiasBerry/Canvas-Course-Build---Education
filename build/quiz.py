"""Turn practice.txt or a private test file into Canvas QTI 1.2.

@mc / @ms  TEKS | stem          options follow, * marks a correct one
@drop      TEKS | text [1] [2]  then  1: *right / wrong / wrong
@match     TEKS | stem          then  left => right  and  ~ extra choice
@scr       TEKS | prompt        then  model: sample response
!          explanation shown after submission
Evidence lines go under the question line, before the choices:
  src: excerpt text || citation          img: file | alt text | caption
  cap: table title                       row: cell | cell   (the first row is the header)
A choice may end with ":: note". The note names the mix-up behind a wrong choice and shows as feedback.
Images sit in a quiz-images folder beside the text file. Choice order is shuffled with a fixed seed so rebuilt files stay stable.
"""
import hashlib, html, pathlib, random, re, zipfile

QTI = ('<?xml version="1.0" encoding="UTF-8"?>\n<questestinterop xmlns="http://www.imsglobal.org/xsd/ims_qtiasiv1p2" '
       'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.imsglobal.org/xsd/ims_qtiasiv1p2 '
       'http://www.imsglobal.org/xsd/ims_qtiasiv1p2p1.xsd">')
KIND = {"mc": "multiple_choice_question", "ms": "multiple_answers_question", "drop": "multiple_dropdowns_question",
        "match": "matching_question", "scr": "essay_question"}
LABEL = {"mc": "Multiple choice", "ms": "Multiselect", "drop": "Inline choice", "match": "Match", "scr": "Short constructed response"}
SCR = ("Score this response out of 2. Two points: gives a correct answer and explains it with accurate evidence. "
       "One point: gives a correct answer with a weak or missing explanation. Zero points: incorrect or missing.")


def gid(*parts):
    return "g" + hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()


def parse(path):
    items, q = [], None
    for l in pathlib.Path(path).read_text().splitlines():
        l = l.strip()
        if not l: continue
        if l[0] == "@":
            head, stem = l[1:].split("|", 1); kind, teks = head.split()
            q = dict(kind=kind, teks=teks, stem=stem.strip(), opts=[], notes={}, blanks={}, pairs=[], extra=[], model="", why="",
                     ev=[], dir=pathlib.Path(path).parent / "quiz-images")
            items.append(q)
        elif l[0] == "!": q["why"] = l[1:].strip()
        elif l.startswith("src:"): q["ev"].append(("src", [x.strip() for x in l[4:].split("||")]))
        elif l.startswith("img:"): q["ev"].append(("img", [x.strip() for x in l[4:].split("|")]))
        elif l.startswith("cap:"): q["ev"].append(("tab", [l[4:].strip()]))
        elif l.startswith("row:"): q["ev"][-1][1].append([x.strip() for x in l[4:].split("|")])
        elif q["kind"] in ("mc", "ms"):
            o, _, note = l.partition("::"); o = o.strip(); c = o.lstrip("*")
            q["opts"].append((c, o[0] == "*"))
            if note: q["notes"][c] = note.strip()
        elif q["kind"] == "drop":
            k, v = l.split(":", 1)
            q["blanks"][k] = [(o.strip().lstrip("*"), o.strip()[0] == "*") for o in v.split(" / ")]
        elif q["kind"] == "match":
            if l[0] == "~": q["extra"].append(l[1:].strip())
            else: q["pairs"].append(tuple(x.strip() for x in l.split("=>")))
        elif l.startswith("model:"): q["model"] = l[6:].strip()
    turn = random.Random(items[0]["stem"] if items else 0).sample(range(4), 4)
    for q in items:
        n = sum(c for _, c in q["opts"])
        ok = {"mc": n == 1 and len(q["opts"]) == 4, "ms": n == 2 and len(q["opts"]) >= 4,
              "drop": q["blanks"] and all(f"[{k}]" in q["stem"] and sum(c for _, c in v) == 1 for k, v in q["blanks"].items()),
              "match": len(q["pairs"]) >= 3, "scr": bool(q["model"])}[q["kind"]]
        assert ok and q["why"], f"{path}: {q['stem'][:60]}"
        assert all(len(x) == {"src": 2, "img": 3}.get(k, len(x)) for k, x in q["ev"]), f"evidence: {path}: {q['stem'][:60]}"
        for k, x in q["ev"]: assert k != "img" or (q["dir"] / x[0]).exists(), f"missing image {q['dir'] / x[0]}"
        rnd = random.Random(q["stem"])
        rnd.shuffle(q["opts"])
        if q["kind"] == "mc":  # spread the correct answers evenly over A to D
            right = q["opts"].pop(next(i for i, o in enumerate(q["opts"]) if o[1]))
            turn.append(turn.pop(0)); q["opts"].insert(turn[-1], right)
        for v in q["blanks"].values(): rnd.shuffle(v)
    return items


e = lambda t: html.escape(t, quote=False)
IMG = "$IMS-CC-FILEBASE$/quiz/"


def evidence(q, base=IMG):
    """HTML for the excerpts, images and tables above a question."""
    b = []
    for k, x in q["ev"]:
        if k == "src":
            b.append(f'<blockquote style="border:1px solid #102844;padding:12px 16px;margin:0 0 14px;"><p>{e(x[0])}</p><p style="text-align:right;">{e(x[1])}</p></blockquote>')
        elif k == "img":
            b.append(f'<p><img src="{base}{x[0]}" alt="{html.escape(x[1])}" style="max-width:100%;height:auto;"/><br/><small>{e(x[2])}</small></p>')
        else:
            c = 'style="border:1px solid #102844;padding:8px 12px;text-align:left;"'
            rows = "".join("<tr>" + "".join(f'<th scope="col" {c}>{e(v)}</th>' if i == 0 else f"<td {c}>{e(v)}</td>" for v in r) + "</tr>" for i, r in enumerate(x[1:]))
            b.append(f'<table style="border-collapse:collapse;margin:0 0 14px;"><caption style="text-align:left;font-weight:bold;">{e(x[0])}</caption><tbody>{rows}</tbody></table>')
    return "".join(b)


def images(items):
    return {x[0]: q["dir"] / x[0] for q in items for k, x in q["ev"] if k == "img"}


raw = lambda h: f'<material><mattext texttype="text/html">{e(h)}</mattext></material>'
mat = lambda t, h=False: (f'<material><mattext texttype="text/html">{e("<p>"+e(t)+"</p>")}</mattext></material>' if h
                          else f'<material><mattext texttype="text/plain">{e(t)}</mattext></material>')


def item_xml(q, seed, n):
    ident = gid(seed, n, q["stem"])
    pts = 2.0 if q["kind"] in ("scr", "ms", "drop") else 1.0
    pres, cond, ids, afb = [], [], [], []
    stem = q["stem"]
    full = '<setvar action="Set" varname="SCORE">100</setvar>'
    if q["kind"] in ("mc", "ms"):
        labs = []
        for i, (o, c) in enumerate(q["opts"]):
            a = str(1000 + n * 10 + i); ids.append(a)
            labs.append(f'<response_label ident="{a}">{mat(o)}</response_label>')
            if o in q["notes"]: afb.append((a, q["notes"][o]))
        card = "Single" if q["kind"] == "mc" else "Multiple"
        pres.append(f'<response_lid ident="response1" rcardinality="{card}"><render_choice>{"".join(labs)}</render_choice></response_lid>')
        eq = [f'<varequal respident="response1">{a}</varequal>' for a in ids]
        right = [c for _, c in q["opts"]]
        if q["kind"] == "mc": test = eq[right.index(True)]
        else: test = "<and>" + "".join(x if c else f"<not>{x}</not>" for x, c in zip(eq, right)) + "</and>"
        cond.append(f'<respcondition continue="No"><conditionvar>{test}</conditionvar>{full}</respcondition>')
    elif q["kind"] == "drop":
        share = round(100 / len(q["blanks"]), 2)
        for k, v in q["blanks"].items():
            labs = "".join(f'<response_label ident="{n}{k}{i}">{mat(o)}</response_label>' for i, (o, _) in enumerate(v))
            pres.append(f'<response_lid ident="response_{k}">{mat(k)}<render_choice>{labs}</render_choice></response_lid>')
            r = [c for _, c in v].index(True); ids += [f"{n}{k}{i}" for i in range(len(v))]
            cond.append(f'<respcondition><conditionvar><varequal respident="response_{k}">{n}{k}{r}</varequal></conditionvar>'
                        f'<setvar varname="SCORE" action="Add">{share}</setvar></respcondition>')
    elif q["kind"] == "match":
        rights = [r for _, r in q["pairs"]] + q["extra"]
        order = sorted(rights, key=lambda r: gid(r))
        rid = {r: f"{5000 + n * 10 + i}" for i, r in enumerate(order)}
        labs = "".join(f'<response_label ident="{rid[r]}">{mat(r)}</response_label>' for r in order)
        for i, (l, r) in enumerate(q["pairs"]):
            a = f"{7000 + n * 10 + i}"; ids.append(a)
            pres.append(f'<response_lid ident="response_{a}">{mat(l)}<render_choice>{labs}</render_choice></response_lid>')
            cond.append(f'<respcondition><conditionvar><varequal respident="response_{a}">{rid[r]}</varequal></conditionvar>'
                        f'<setvar varname="SCORE" action="Add">{100/len(q["pairs"]):.2f}</setvar></respcondition>')
    else:
        pres.append('<response_str ident="response1" rcardinality="Single"><render_fib><response_label ident="answer1" rshuffle="No"/></render_fib></response_str>')
        cond.append('<respcondition continue="No"><conditionvar><other/></conditionvar></respcondition>')
    why = q["why"] + (f' Sample response: {q["model"]}' if q["model"] else "")
    fields = [("question_type", KIND[q["kind"]]), ("points_possible", str(pts)), ("original_answer_ids", ",".join(ids)),
              ("assessment_question_identifierref", gid(ident, "aq"))]
    meta = "".join(f"<qtimetadatafield><fieldlabel>{k}</fieldlabel><fieldentry>{v}</fieldentry></qtimetadatafield>" for k, v in fields)
    fb = '<respcondition continue="Yes"><conditionvar><other/></conditionvar><displayfeedback feedbacktype="Response" linkrefid="general_fb"/></respcondition>'
    fb += "".join(f'<respcondition continue="Yes"><conditionvar><varequal respident="response1">{a}</varequal></conditionvar><displayfeedback feedbacktype="Response" linkrefid="{a}_fb"/></respcondition>' for a, _ in afb)
    notes = "".join(f'<itemfeedback ident="{a}_fb"><flow_mat>{mat(t, True)}</flow_mat></itemfeedback>' for a, t in afb)
    return (f'<item ident="{ident}" title="{LABEL[q["kind"]]} TEKS {q["teks"]}"><itemmetadata><qtimetadata>{meta}</qtimetadata></itemmetadata>'
            f'<presentation>{raw(evidence(q) + "<p>" + e(stem) + "</p>")}{"".join(pres)}</presentation><resprocessing><outcomes><decvar maxvalue="100" minvalue="0" varname="SCORE" vartype="Decimal"/></outcomes>'
            f'{fb}{"".join(cond)}</resprocessing><itemfeedback ident="general_fb"><flow_mat>{mat(why, True)}</flow_mat></itemfeedback>{notes}</item>'), pts


def assessment(title, items, seed, attempts="-1"):
    xml = [item_xml(q, seed, i + 1) for i, q in enumerate(items)]
    return (QTI + f'<assessment ident="{gid(seed)}" title="{e(title)}"><qtimetadata><qtimetadatafield><fieldlabel>cc_maxattempts</fieldlabel>'
            f'<fieldentry>{attempts}</fieldentry></qtimetadatafield></qtimetadata><section ident="root_section">'
            + "".join(x for x, _ in xml) + "</section></assessment></questestinterop>"), sum(p for _, p in xml)


def meta(title, desc, seed, pts, practice, group):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<quiz identifier="%s" xmlns="http://canvas.instructure.com/xsd/cccv1p0" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://canvas.instructure.com/xsd/cccv1p0 https://canvas.instructure.com/xsd/cccv1p0.xsd">'
            "<title>%s</title><description>%s</description><shuffle_answers>true</shuffle_answers><scoring_policy>keep_highest</scoring_policy>"
            "<hide_results>%s</hide_results><quiz_type>%s</quiz_type><points_possible>%s</points_possible><show_correct_answers>%s</show_correct_answers>"
            "<allowed_attempts>%s</allowed_attempts><one_question_at_a_time>false</one_question_at_a_time><could_be_locked>false</could_be_locked>"
            "<available>false</available><assignment_group_identifierref>%s</assignment_group_identifierref></quiz>") % (
        gid(seed), e(title), e(desc), "" if practice else "always", "practice_quiz" if practice else "assignment", pts,
        "true" if practice else "false", "-1" if practice else "1", group)


def qti_zip(path, title, desc, items, seed, practice):
    """A stand-alone QTI archive for New Quizzes (Build > Import Content) or course import."""
    xml, pts = assessment(title, items, seed, "-1" if practice else "1")
    i = gid(seed)
    man = (f'<?xml version="1.0" encoding="UTF-8"?>\n<manifest identifier="{gid(seed,"m")}" xmlns="http://www.imsglobal.org/xsd/imsccv1p1/imscp_v1p1">'
           '<metadata><schema>IMS Content</schema><schemaversion>1.1.3</schemaversion></metadata><organizations/><resources>'
           f'<resource identifier="{i}" type="imsqti_xmlv1p2"><file href="{i}/{i}.xml"/><dependency identifierref="{i}_m"/></resource>'
           f'<resource identifier="{i}_m" type="associatedcontent/imscc_xmlv1p1/learning-application-resource" href="{i}/assessment_meta.xml">'
           f'<file href="{i}/assessment_meta.xml"/></resource>' + "".join(f'<resource identifier="{gid("img", n)}" type="webcontent" href="web_resources/quiz/{n}"><file href="web_resources/quiz/{n}"/></resource>' for n in images(items)) + "</resources></manifest>")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, c in (("imsmanifest.xml", man), (f"{i}/{i}.xml", xml), (f"{i}/assessment_meta.xml", meta(title, desc, seed, pts, practice, gid("group", practice)))):
            z.writestr(zipfile.ZipInfo(n, (2027, 1, 1, 0, 0, 0)), c)
        for n, f in images(items).items(): z.writestr(zipfile.ZipInfo(f"web_resources/quiz/{n}", (2027, 1, 1, 0, 0, 0)), f.read_bytes())
    return pts
