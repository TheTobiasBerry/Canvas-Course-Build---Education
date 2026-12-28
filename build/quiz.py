"""Turn practice.txt or a private test file into Canvas QTI 1.2.

@mc / @ms  TEKS | stem          options follow, * marks a correct one
@drop      TEKS | text [1] [2]  then  1: *right / wrong / wrong
@match     TEKS | stem          then  left => right  and  ~ extra choice
@scr       TEKS | prompt        then  model: sample response
!          explanation shown after submission
Choice order is shuffled with a fixed seed so rebuilt files stay stable.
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
            q = dict(kind=kind, teks=teks, stem=stem.strip(), opts=[], blanks={}, pairs=[], extra=[], model="", why="")
            items.append(q)
        elif l[0] == "!": q["why"] = l[1:].strip()
        elif q["kind"] in ("mc", "ms"): q["opts"].append((l.lstrip("*"), l[0] == "*"))
        elif q["kind"] == "drop":
            k, v = l.split(":", 1)
            q["blanks"][k] = [(o.strip().lstrip("*"), o.strip()[0] == "*") for o in v.split(" / ")]
        elif q["kind"] == "match":
            if l[0] == "~": q["extra"].append(l[1:].strip())
            else: q["pairs"].append(tuple(x.strip() for x in l.split("=>")))
        elif l.startswith("model:"): q["model"] = l[6:].strip()
    for q in items:
        n = sum(c for _, c in q["opts"])
        ok = {"mc": n == 1 and len(q["opts"]) == 4, "ms": n == 2 and len(q["opts"]) >= 4,
              "drop": q["blanks"] and all(f"[{k}]" in q["stem"] and sum(c for _, c in v) == 1 for k, v in q["blanks"].items()),
              "match": len(q["pairs"]) >= 3, "scr": bool(q["model"])}[q["kind"]]
        assert ok and q["why"], f"{path}: {q['stem'][:60]}"
        rnd = random.Random(q["stem"])
        rnd.shuffle(q["opts"])
        for v in q["blanks"].values(): rnd.shuffle(v)
    return items


e = lambda t: html.escape(t, quote=False)
mat = lambda t, h=False: (f'<material><mattext texttype="text/html">{e("<p>"+e(t)+"</p>")}</mattext></material>' if h
                          else f'<material><mattext texttype="text/plain">{e(t)}</mattext></material>')


def item_xml(q, seed, n):
    ident = gid(seed, n, q["stem"])
    pts = 2.0 if q["kind"] in ("scr", "ms", "drop") else 1.0
    pres, cond, ids = [], [], []
    stem = q["stem"]
    full = '<setvar action="Set" varname="SCORE">100</setvar>'
    if q["kind"] in ("mc", "ms"):
        labs = []
        for i, (o, c) in enumerate(q["opts"]):
            a = str(1000 + n * 10 + i); ids.append(a)
            labs.append(f'<response_label ident="{a}">{mat(o)}</response_label>')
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
    return (f'<item ident="{ident}" title="{LABEL[q["kind"]]} TEKS {q["teks"]}"><itemmetadata><qtimetadata>{meta}</qtimetadata></itemmetadata>'
            f'<presentation>{mat(stem, True)}{"".join(pres)}</presentation><resprocessing><outcomes><decvar maxvalue="100" minvalue="0" varname="SCORE" vartype="Decimal"/></outcomes>'
            f'{fb}{"".join(cond)}</resprocessing><itemfeedback ident="general_fb"><flow_mat>{mat(why, True)}</flow_mat></itemfeedback></item>'), pts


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
           f'<file href="{i}/assessment_meta.xml"/></resource></resources></manifest>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, c in (("imsmanifest.xml", man), (f"{i}/{i}.xml", xml), (f"{i}/assessment_meta.xml", meta(title, desc, seed, pts, practice, gid("group", practice)))):
            z.writestr(zipfile.ZipInfo(n, (2027, 1, 1, 0, 0, 0)), c)
    return pts
