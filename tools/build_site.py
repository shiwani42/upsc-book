#!/usr/bin/env python3
"""Build the UPSC prep site from work/docs/*.md and work/qb/*.json.

Usage: PYTHONPATH=<dir with markdown pkg> python3 -I tools/build_site.py <project_root>

Docs: Markdown with a front-matter block:
    ---
    title: Polity Concept Guide
    group: concepts            # qb-prelims | qb-mains | trends | concepts | current | reference
    order: 10
    description: One sentence.
    ---
  Fenced blocks ```heatmap and ```bars hold JSON and render as theme-aware charts:
    heatmap: {"title":..., "cols":[...], "rows":[...], "values":[[...]], "unit":"Qs"}
    bars:    {"title":..., "labels":[...], "values":[...], "unit":"%"}

Question banks: JSON (see QB_SCHEMA in work/README.md).
"""
import glob
import html
import json
import os
import re
import shutil
import sys

import markdown

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
DOCS = os.path.join(ROOT, "work", "docs")
QB = os.path.join(ROOT, "work", "qb")
OUT = os.path.join(ROOT, "site")

GROUPS = [
    ("qb-prelims", "Prelims 2027 question banks", "Two full predicted sets each for GS Paper I and CSAT. Tap to answer, then check your score.", "Prelims sets"),
    ("qb-mains", "Mains 2027 question banks", "Two full predicted sets for Essay, GS I–IV and Geography optional, in UPSC's format, with toppers' handwritten answers to compare against.", "Mains sets"),
    ("trends", "Patterns & trends", "What the papers from 2016–2026 actually show, paper by paper and across the exam.", "Trends"),
    ("concepts", "Concept guides", "Every concept UPSC has tested, organised by subject, taught from the ground up.", "Concepts"),
    ("current", "Current affairs digests", "Sourced news from Nov 2025 onward, mapped to the syllabus with Prelims and Mains angles.", "Current affairs"),
    ("reference", "Reference", "Calendar, sources and how this was built.", "Reference"),
]

_P = {
    "qb-prelims": '<path d="M9 4h6M8 4H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-2"/><circle cx="8.5" cy="10" r="1.2"/><path d="M12 10h4"/><circle cx="8.5" cy="15" r="1.2"/><path d="M12 15h4"/>',
    "qb-mains": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
    "trends": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "concepts": '<path d="M2 5.5C4.5 4 8 4 12 6c4-2 7.5-2 10-.5V19c-2.5-1.5-6-1.5-10 .5-4-2-7.5-2-10-.5z"/><path d="M12 6v13.5"/>',
    "current": '<path d="M4 5h13v14a1 1 0 0 0 1 1H5a1 1 0 0 1-1-1z"/><path d="M17 9h3v10a1 1 0 0 1-2 0M7.5 9h6M7.5 12.5h6M7.5 16h4"/>',
    "reference": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.01"/>',
}


def icon(g):
    return f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">{_P.get(g, _P["reference"])}</svg>'

esc = html.escape


def front_matter(text):
    meta = {}
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    v = v.strip()
                    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                        v = v[1:-1]
                    meta[k.strip()] = v
            text = text[end + 4:]
    return meta, text


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


# ---------- charts ----------

def render_heatmap(spec):
    cols, rows, vals = spec["cols"], spec["rows"], spec["values"]
    flat = [v for r in vals for v in r if isinstance(v, (int, float))]
    mx = max(flat) if flat else 1
    unit = spec.get("unit", "")
    h = [f'<figure class="chart heat"><figcaption>{esc(spec.get("title", ""))}</figcaption><div class="scroll"><table><thead><tr><th></th>']
    h += [f"<th>{esc(str(c))}</th>" for c in cols]
    h.append("</tr></thead><tbody>")
    for name, r in zip(rows, vals):
        h.append(f'<tr><th scope="row">{esc(str(name))}</th>')
        for v in r:
            if isinstance(v, (int, float)):
                pct = round(100 * v / mx) if mx else 0
                h.append(f'<td{" class=\"hi\"" if pct >= 55 else ""} style="--p:{pct}%" title="{esc(str(name))}: {v}{esc(unit)}">{v:g}</td>')
            else:
                h.append('<td class="na">–</td>')
        h.append("</tr>")
    h.append("</tbody></table></div>")
    if spec.get("note"):
        h.append(f'<p class="chart-note">{esc(spec["note"])}</p>')
    h.append("</figure>")
    return "".join(h)


def render_bars(spec):
    labels, vals = spec["labels"], spec["values"]
    mx = max(vals) if vals else 1
    unit = spec.get("unit", "")
    h = [f'<figure class="chart bars"><figcaption>{esc(spec.get("title", ""))}</figcaption><div class="bar-list">']
    for l, v in zip(labels, vals):
        w = 100 * v / mx if mx else 0
        h.append(f'<div class="bar-row"><span class="bar-label">{esc(str(l))}</span><span class="bar-track"><span class="bar-fill" style="width:{w:.1f}%"></span></span><span class="bar-val">{v:g}{esc(unit)}</span></div>')
    h.append("</div>")
    if spec.get("note"):
        h.append(f'<p class="chart-note">{esc(spec["note"])}</p>')
    h.append("</figure>")
    return "".join(h)


def charts(md_text):
    def sub(m):
        kind, body = m.group(1), m.group(2)
        try:
            spec = json.loads(body)
            out = render_heatmap(spec) if kind == "heatmap" else render_bars(spec)
        except Exception as e:  # keep build going; show the problem in-page
            out = f'<pre class="chart-error">Chart could not be drawn ({esc(str(e))})</pre>'
        return "\n\n" + out + "\n\n"
    return re.sub(r"```(heatmap|bars)\s*\n(.*?)\n```", sub, md_text, flags=re.S)


# ---------- verification tags -> small badges ----------

_UNV = re.compile(r"(?:<em>)?[\[(](?:unverified|Wiki-only|wiki|secondary|bg — verify|not re-verified 2026[^\])]*|reported, not re-checked in 2026|not re-checked in 2026)[\])](?:</em>)?")
_CONF = re.compile(r"\[conflict\]")
_STATIC = re.compile(r" ?[(\[]static[)\]]")
_QUIET = re.compile(r" ?\[(?:static|bg)\]")


def flags(h):
    h = _UNV.sub('<span class="flag" title="Not confirmed from a primary source. Check before relying on it.">unverified</span>', h)
    h = _CONF.sub('<span class="flag" title="Sources disagree; both versions are given.">sources differ</span>', h)
    return _QUIET.sub("", h)


# ---------- question banks ----------

CONF = {"high": "High", "medium": "Medium", "low": "Low"}


LIST_START = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")


def fix_lists(s):
    """Markdown needs a blank line before a list; agents often omit it."""
    out = []
    for ln in (s or "").split("\n"):
        if out and LIST_START.match(ln) and out[-1].strip() and not LIST_START.match(out[-1]) and not out[-1].startswith((" ", "\t")):
            out.append("")
        out.append(ln)
    return "\n".join(out)


def md_inline(s):
    return flags(markdown.markdown(fix_lists(s), extensions=["extra", "sane_lists"]))


def render_reveal(q, prelims):
    parts = []
    if prelims and q.get("answer"):
        parts.append(f'<p class="ans">Answer: <strong>({esc(q["answer"])})</strong></p>')
    if q.get("explanation"):
        parts.append(f'<div class="expl">{md_inline(q["explanation"])}</div>')
    if q.get("answer_outline"):
        parts.append(f'<h4>Answer outline</h4><div class="outline">{md_inline(q["answer_outline"])}</div>')
    if q.get("why"):
        parts.append(f'<h4>Why this is predicted</h4><div class="why">{md_inline(q["why"])}</div>')
    if q.get("related_pyq"):
        parts.append("<h4>Related past questions</h4><ul class=\"pyq\">" + "".join(f"<li>{esc(p)}</li>" for p in q["related_pyq"]) + "</ul>")
    if q.get("sources"):
        parts.append("<h4>Sources</h4><ul class=\"src\">" + "".join(
            f'<li><a href="{esc(s)}" target="_blank" rel="noopener">{esc(re.sub(r"^https?://(www\.)?", "", s)[:70])}</a></li>' for s in q["sources"]) + "</ul>")
    if not parts:
        return ""
    label = "Answer, explanation & rationale" if prelims else "Outline & rationale"
    return f'<details class="reveal"><summary>{label}</summary>{"".join(parts)}</details>'


def render_question(q, prelims, slug=""):
    no = esc(str(q.get("no", "")))
    marks = q.get("marks")
    words = q.get("words")
    side = ""
    if not prelims and marks:
        side = f'<span class="marks">{esc(str(marks))}</span>'
    body = [f'<div class="q-text">{md_inline(q.get("text", ""))}</div>']
    if q.get("subparts"):
        body.append('<ol class="subparts">')
        for sp in q["subparts"]:
            m = f'<span class="marks">{esc(str(sp["marks"]))}</span>' if sp.get("marks") else ""
            w = f' <span class="words">(Answer in {esc(str(sp["words"]))} words)</span>' if sp.get("words") else ""
            body.append(f'<li><span class="sp-label">{esc(sp.get("label", ""))}</span><div>{md_inline(sp.get("text", ""))}{w}</div>{m}</li>')
        body.append("</ol>")
    ans = ""
    if prelims and q.get("options"):
        ans = f' data-ans="{esc(str(q.get("answer", "")).strip().lower())}"'
        body.append('<ol class="opts">')
        for k in ("a", "b", "c", "d"):
            if k in q["options"]:
                body.append(f'<li><button type="button" class="opt" data-k="{k}" aria-pressed="false"><span class="opt-k">({k})</span><span>{esc(str(q["options"][k]))}</span></button></li>')
        body.append("</ol>")
    if words and not q.get("subparts"):
        body.append(f'<p class="words">(Answer in {esc(str(words))} words)</p>')
    meta = render_meta(q, prelims, total_marks(q))
    return (f'<article class="q" id="q{no}"{ans}><div class="q-head"><span class="qn">{no}.</span>{side}</div>'
            f'<div class="q-body">{"".join(body)}{meta}{render_reveal(q, prelims)}{"" if prelims else render_topper(slug, q)}</div></article>')


def render_qb(d):
    prelims = d.get("exam") == "prelims"
    head = []
    if d.get("instructions"):
        head.append(f'<details class="instructions"><summary>Question paper instructions</summary><p class="paper-code">{esc(d.get("code", ""))}</p><h2>Question paper specific instructions</h2><p class="lead">Please read each of the following instructions carefully before attempting questions:</p><ul>')
        head += [f"<li>{md_inline(i)}</li>" for i in d["instructions"]]
        head.append("</ul></details>")
    if prelims:
        tools = ('<div class="qb-tools"><button type="button" class="btn primary" id="timer-btn" aria-pressed="false">Start 2-hour timer</button>'
                 '<button type="button" class="btn" id="toggle-all" aria-pressed="false" data-on="Hide all answers">Show all answers</button>'
                 '<p class="hint">Tap an option to mark it. Your answers are kept on this device, so you can stop and come back.</p></div>')
    else:
        tools = ('<div class="qb-tools"><button type="button" class="btn" id="toggle-all" aria-pressed="false" data-on="Hide all outlines">Show all outlines</button>'
                 '<p class="hint">Start a question\'s timer and write on paper. Then mark it written and compare with the outline and a topper\'s answer.</p></div>')
    secs = []
    nq = 0
    for s in d.get("sections", []):
        sh = ""
        if s.get("name"):
            sh = f'<h2 class="sec-name">{esc(s["name"])}</h2>'
        if s.get("note"):
            sh += f'<div class="sec-note">{md_inline(s["note"])}</div>'
        nq += len(s.get("questions", []))
        qs = "".join(render_question(q, prelims, d.get("_slug", "")) for q in s.get("questions", []))
        secs.append(f'<section class="paper-sec">{sh}{qs}</section>')
    omr = ""
    if prelims and nq:
        per = float(d.get("max_marks", 2 * nq)) / nq
        omr = (f'<div class="omr" id="omr" data-per="{per:g}" data-n="{nq}" data-paper="{esc(d.get("paper", ""))}"><div class="omr-in">'
               f'<div class="omr-stat" id="omr-stat" aria-live="polite"><b>0</b> of {nq} answered</div>'
               '<span class="omr-time" id="omr-time" hidden></span>'
               '<div class="omr-btns"><button type="button" class="btn" id="omr-wrong" aria-pressed="false" hidden>Only mistakes</button>'
               '<button type="button" class="btn" id="omr-reset">Clear</button>'
               '<button type="button" class="btn primary" id="omr-check">Check score</button></div></div></div>')
    elif nq:
        omr = (f'<div class="omr" id="mains-bar"><div class="omr-in"><div class="omr-stat"><b id="mains-done">0</b> of {nq} written'
               '<span class="omr-meter"><i id="mains-meter"></i></span></div>'
               '<a class="btn" href="saved.html">Saved questions</a></div></div>')
    foot = ""
    if d.get("notes"):
        foot = f'<details class="qb-notes"><summary>About this set: how it was built and how to use it</summary>{md_inline(d["notes"])}</details>'
    return f'<div class="sheet">{"".join(head)}{tools}{"".join(secs)}</div>{omr}{foot}'


# ---------- topper answer copies ----------
# Data comes from tools/toppers/*.py (match.py, render_pages.py) and the notes written per answer.

TOP = os.path.join(ROOT, "work", "toppers")
TOP_IMG = os.path.join(TOP, "img")
TOP_CAT = os.path.join(ROOT, "reference", "topper_copies", "catalog.json")
TP_LEVEL = {"close": ("Same theme", "tp-close"), "related": ("Related question", "tp-rel"),
            "area": ("Same syllabus area", "tp-area")}
PAPER_NAME = {"GS1": "GS I", "GS2": "GS II", "GS3": "GS III", "GS4": "GS IV", "ESSAY": "Essay"}


def _jload(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _top():
    if not hasattr(_top, "d"):
        notes = {}
        for f in sorted(glob.glob(os.path.join(TOP, "notes", "*.json"))):
            for n in _jload(f, []):
                notes[n["id"]] = n
        _top.d = dict(matches=_jload(os.path.join(TOP, "matches.json"), {}),
                      answers=_jload(os.path.join(TOP, "answers.json"), {}),
                      pages=_jload(os.path.join(TOP, "pages.json"), {}),
                      cat=_jload(TOP_CAT, {}), notes=notes)
    return _top.d


def _md1(s):
    h = md_inline(s).strip()
    return h[3:-4] if h.startswith("<p>") and h.endswith("</p>") and h.count("<p>") == 1 else h


def _tp_list(cls, items):
    items = [i for i in items or [] if i]
    return f'<ul class="{cls}">' + "".join(f"<li>{_md1(i)}</li>" for i in items) + "</ul>" if items else ""


def topper_who(aid):
    D = _top()
    c = D["cat"].get(D["answers"][aid]["pdf"], {})
    return f'{c.get("name", "")} · AIR {c.get("rank", "")}'


def topper_block(aid, label="", level=None, backlinks="", more=False):
    D = _top()
    a, pg = D["answers"].get(aid), D["pages"].get(aid)
    if not a or not pg:
        return ""
    c, n = D["cat"].get(a["pdf"], {}), D["notes"].get(aid, {})
    q = n.get("question") or a["text"]
    paper = PAPER_NAME.get(a.get("paper", ""), a.get("paper", ""))
    lvl = ""
    if level in TP_LEVEL:
        t, cls = TP_LEVEL[level]
        lvl = f'<span class="tp-match {cls}">{t}</span>'
    lab = f'<span class="tp-part">{esc(label)}</span>' if label else ""
    nums = [int(os.path.splitext(os.path.basename(p[0]))[0]) for p in pg]
    imgs = "".join(
        f'<a href="assets/toppers/{esc(f)}" target="_blank" rel="noopener" class="tp-pg">'
        f'<img src="assets/toppers/{esc(f)}" width="{w}" height="{h}" loading="lazy" decoding="async" '
        f'alt="Page {k + 1} of {esc(c.get("name", "the topper"))}\'s handwritten {esc(paper)} answer"></a>'
        for k, (f, w, h) in enumerate(pg))
    hint = f'<p class="tp-hint">{len(pg)} pages · swipe or scroll sideways · tap to view and zoom</p>' if len(pg) > 1 else '<p class="tp-hint">Tap to view and zoom</p>'
    notes = ""
    if n:
        bits = []
        if n.get("structure"):
            bits.append(f'<h4>How it is built</h4><p class="tp-struct">{esc(n["structure"])}</p>')
        if n.get("strengths"):
            bits.append("<h4>What earns the marks</h4>" + _tp_list("tp-good", n["strengths"]))
        if n.get("gaps"):
            bits.append("<h4>Could be sharper</h4>" + _tp_list("tp-gap", n["gaps"]))
        if n.get("check"):
            bits.append("<h4>Now check your own answer</h4>" + _tp_list("tp-check", n["check"]))
        notes = f'<div class="tp-notes">{"".join(bits)}</div>'
    rng = f"page {nums[0]}" if len(nums) == 1 else f"pages {nums[0]}–{nums[-1]}"
    src = (f'<p class="tp-src">{esc(c.get("name", ""))}, AIR {esc(str(c.get("rank", "")))} in CSE {esc(str(c.get("cse", "")))}, wrote this in '
           f'{esc(c.get("institute", ""))}\'s {esc(c.get("label", "test series"))} ({rng} of the copy). '
           f'<a href="{esc(c.get("pdf_url", ""))}#page={nums[0]}" target="_blank" rel="noopener">Full copy (PDF)</a> · '
           f'<a href="{esc(c.get("source", ""))}" target="_blank" rel="noopener">Source</a>{backlinks}</p>')
    if more:
        sid, sname = _tp_subject(aid)
        cnt = len(_tp_tree()[a["paper"]][sname])
        if cnt > 1:
            src += (f'<p class="tp-more"><a href="topper-answers.html#{sid}">{cnt} topper answers on {esc(sname)} '
                    f'({esc(paper)}) →</a></p>')
    return (f'<section class="tp-ans" data-answer="{esc(aid)}"><div class="tp-head">{lab}{lvl}'
            f'<p class="tp-q"><span class="tp-ql">The topper answered</span>{esc(q)}</p></div>'
            f'<div class="tp-pages">{imgs}</div>{hint}{notes}{src}</section>')


def render_topper(slug, q):
    D = _top()
    m = D["matches"].get(slug)
    if not m:
        return ""
    keys = []
    if q.get("subparts") and not q.get("text"):
        keys = [(f'{q["no"]}{re.sub(r"[^a-z]", "", sp.get("label", ""))}', sp.get("label", "")) for sp in q["subparts"]]
    else:
        keys = [(str(q.get("no", "")), "")]
    blocks, who = [], []
    for k, label in keys:
        for hit in m.get(k, [])[:1]:
            b = topper_block(hit["id"], label, hit.get("level"), more=True)
            if b:
                blocks.append(b)
                who.append(topper_who(hit["id"]))
    if not blocks:
        return ""
    whos = " & ".join(dict.fromkeys(who))
    return (f'<details class="topper"><summary><span class="tp-sl"><span class="tp-sum">Compare with a topper\'s answer</span>'
            f'<span class="tp-who">{esc(whos)}</span></span></summary><div class="tp">{"".join(blocks)}</div></details>')


TP_ORDER = ["ESSAY", "GS1", "GS2", "GS3", "GS4"]


def _tp_subject(aid):
    a = _top()["answers"][aid]
    subj = re.sub(r"^(GS\d|Essay)\s*[:·]\s*", "", a.get("subject") or a.get("paper")) or "Other"
    return "tp-" + a["paper"].lower() + "-" + slugify(subj), subj


def _tp_tree():
    if not hasattr(_tp_tree, "t"):
        t = {}
        for aid in _top()["pages"]:
            t.setdefault(_top()["answers"][aid]["paper"], {}).setdefault(_tp_subject(aid)[1], []).append(aid)
        _tp_tree.t = t
    return _tp_tree.t


def _ta_id(aid):
    return "ta-" + re.sub(r"[^a-z0-9]+", "-", aid.lower()).strip("-")


# Which library sections each Mains-relevant guide should point to: (paper, subject keyword or None for all).
TP_LINKS = {
    "trends-mains-essay": [("ESSAY", None)], "trends-mains-gs1": [("GS1", None)], "trends-mains-gs2": [("GS2", None)],
    "trends-mains-gs3": [("GS3", None)], "trends-mains-gs4": [("GS4", None)],
    "concepts-essay": [("ESSAY", None)], "concepts-ethics": [("GS4", None)],
    "concepts-polity-governance": [("GS2", k) for k in ("Constitution", "Executive", "Parliament", "Federalism", "Elections",
                                                        "Bodies", "Governance", "Pressure", "Welfare", "Health", "Poverty")],
    "concepts-international-relations": [("GS2", k) for k in ("Bilateral", "Neighbourhood", "International Institutions", "Diaspora")],
    "concepts-economy": [("GS3", k) for k in ("Economic Growth", "Inclusive", "Agriculture", "Land Reforms")],
    "concepts-environment": [("GS3", k) for k in ("Environment", "Disaster")],
    "concepts-science-security": [("GS3", k) for k in ("Science", "IT, Space", "Cyber", "Internal Security", "Border")],
    "concepts-history-culture": [("GS1", k) for k in ("Art", "Modern History", "World History")],
    "concepts-geography-society": [("GS1", k) for k in ("Physical Geography", "Geophysical", "Resources", "Indian Society",
                                                        "Women", "Globalization")],
}


def topper_callout(slug):
    if not _top()["pages"]:
        return ""
    rules = TP_LINKS.get(slug) or TP_LINKS.get(re.sub(r"-\d+$", "", slug))
    if not rules:
        return ""
    tree, chips, total = _tp_tree(), [], 0
    for paper, kw in rules:
        for subj in sorted(tree.get(paper, {}), key=lambda s: -len(tree[paper][s])):
            if kw is None or kw.lower() in subj.lower():
                n = len(tree[paper][subj])
                total += n
                chips.append(f'<a class="pill" href="topper-answers.html#tp-{paper.lower()}-{slugify(subj)}">{esc(subj)} <b>{n}</b></a>')
    if not total:
        return ""
    papers = " and ".join(dict.fromkeys(PAPER_NAME[p] for p, _ in rules))
    return (f'<aside class="tp-callout"><p class="tp-c-h">See it done by toppers</p>'
            f'<p>{total} handwritten {esc(papers)} answers by recent rankers on this material, each with notes on what earns marks '
            f'and a checklist for your own answer. Write yours first, then compare.</p>'
            f'<p class="tp-c-chips">{"".join(dict.fromkeys(chips))}</p></aside>')


def topper_library():
    D = _top()
    if not D["pages"]:
        return None
    sets = {}
    for f in glob.glob(os.path.join(QB, "mains-*.json")):
        sets[os.path.basename(f)[:-5]] = _jload(f, {}).get("title", "")
    order = TP_ORDER
    tree = _tp_tree()
    body, toc, search = [], [], []
    n_all = 0
    for paper in order:
        if paper not in tree:
            continue
        pid = "tp-" + paper.lower()
        pn = PAPER_NAME[paper]
        cnt = sum(len(v) for v in tree[paper].values())
        n_all += cnt
        body.append(f'<h2 id="{pid}">{esc(pn)} <span class="cnt">{cnt}</span></h2>')
        subs = []
        for subj in sorted(tree[paper], key=lambda s: (-len(tree[paper][s]), s)):
            sid = pid + "-" + slugify(subj)
            subs.append(f'<li><a href="#{sid}">{esc(subj)}</a></li>')
            body.append(f'<h3 id="{sid}">{esc(subj)}</h3>')
            for aid in sorted(tree[paper][subj], key=lambda i: D["cat"].get(D["answers"][i]["pdf"], {}).get("rank", 999)):
                a = D["answers"][aid]
                links = []
                for u in a.get("used_by", []):
                    s, k = u.split("#")
                    no = re.match(r"\d+", k).group(0)
                    t = re.sub(r"^Mains 2027 · ", "", sets.get(s, s))
                    links.append(f'<a href="{esc(s)}.html#q{no}">{esc(t)} · Q{esc(k)}</a>')
                back = (" · Predicted: " + ", ".join(links)) if links else ""
                q = D["notes"].get(aid, {}).get("question") or a["text"]
                search.append({"k": "t", "t": f"Topper answer · {pn} · {subj}", "s": topper_who(aid), "b": q[:600],
                               "u": f"topper-answers.html#{_ta_id(aid)}"})
                body.append(f'<details class="topper tp-lib" id="{_ta_id(aid)}"><summary><span class="tp-sl"><span class="tp-sum">{esc(q)}</span>'
                            f'<span class="tp-who">{esc(topper_who(aid))}</span></span></summary>'
                            f'<div class="tp">{topper_block(aid, backlinks=back)}</div></details>')
        toc.append(f'<li><a href="#{pid}">{esc(pn)}</a><ul>{"".join(subs)}</ul></li>')
    intro = open(os.path.join(TOP, "intro.md"), encoding="utf-8").read() if os.path.exists(os.path.join(TOP, "intro.md")) else ""
    title = "Topper answers by topic"
    desc = "Handwritten Mains answers by recent toppers, sorted by syllabus topic, with notes on what to copy and what to check in your own answer."
    html_body = (f'<h1>{esc(title)}</h1><p class="dek">{esc(desc)}</p>' + md_inline(intro) + "".join(body))
    return dict(group="qb-mains", order=55.0, slug="topper-answers", tp_search=search, title=title, desc=desc,
                chips=[f"{n_all} answers", "Essay, GS I–IV"], eyebrow=[f"{n_all} answers"], body=html_body,
                toc=f'<div class="toc"><ul>{"".join(toc)}</ul></div>')


# ---------- page shell ----------

def total_marks(q):
    if q.get("marks"):
        try:
            return float(q["marks"])
        except (TypeError, ValueError):
            return 0
    return float(sum(float(sp.get("marks") or 0) for sp in q.get("subparts", [])))


SAVE_BTN = ('<button type="button" class="save" aria-pressed="false"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true">'
            '<path d="M6 3h12v18l-6-4.5L6 21z"/></svg><span>Save</span></button>')


def render_meta(q, prelims=False, marks=0):
    bits = []
    if not prelims and marks:
        mins = round(marks * 0.72)  # UPSC pace: 180 minutes for 250 marks
        bits.append(f'<button type="button" class="qtimer" data-min="{mins}"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M9.5 2.5h5"/></svg>{mins} min</button>')
        bits.append('<button type="button" class="wrote" aria-pressed="false">Mark written</button>')
    if prelims and q.get("options"):
        bits.append('<span class="verdict"></span>')
    if q.get("topic"):
        bits.append(f'<span class="tag">{esc(_STATIC.sub("", q["topic"]))}</span>')
    if q.get("confidence"):
        c = q["confidence"].lower()
        bits.append(f'<span class="conf conf-{esc(c)}">{CONF.get(c, esc(c))} likelihood</span>')
    bits.append(SAVE_BTN)
    return f'<div class="q-meta">{"".join(bits)}</div>'


def topbar(group=None):
    sections = [("concepts", "Library"), ("qb-prelims", "Prelims"), ("qb-mains", "Mains"),
                ("trends", "Paper analysis"), ("current", "Current affairs")]
    nav = "".join(f'<a href="index.html#{key}" data-section="{key}"'
                  + (' aria-current="page"' if key == (group or "concepts") else '')
                  + f'>{name}</a>' for key, name in sections)
    return (f'<header class="topbar"><div class="wrap bar">'
            '<a class="brand" href="index.html"><svg width="34" height="32" viewBox="0 0 34 32" aria-hidden="true">'
            '<path fill="currentColor" d="M1 5l14 5v19L1 24zm32 0L19 10v19l14-5z"/>'
            '<path fill="#d74926" d="M7 0l10 4 10-4v4L17 8 7 4z"/></svg>UPSC Book</a>'
            f'<div class="tools"><button type="button" class="iconbtn" data-search aria-label="Search (press /)"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><span class="lbl">Search</span></button>'
            f'<a class="iconbtn" href="saved.html" aria-label="Saved questions"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12v18l-6-4.5L6 21z"/></svg><span class="lbl">Saved</span><span class="badge" data-saved-count hidden></span></a>'
            '<button class="iconbtn theme-switch" type="button" aria-label="Toggle color theme">'
            '<svg class="ico moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 13A9 9 0 0 1 11 3a9 9 0 1 0 10 10Z"/></svg>'
            '<svg class="ico sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></svg>'
            '</button></div>'
            f'<nav class="mainnav" aria-label="Sections">{nav}</nav></div><div class="progress" aria-hidden="true"></div></header>')


def eyebrow(group, extra=()):
    g = next((x for x in GROUPS if x[0] == group), None)
    bits = [f'<a href="index.html#{group}">{icon(group)}{esc(g[1] if g else group)}</a>']
    bits += [f'<span class="dot" aria-hidden="true">·</span><span>{esc(e)}</span>' for e in extra if e]
    return f'<p class="eyebrow">{"".join(bits)}</p>'


def pager(prev, nxt):
    if not prev and not nxt:
        return ""
    h = ['<nav class="pager" aria-label="More in this section">']
    if prev:
        h.append(f'<a class="pv" href="{esc(prev["slug"])}.html"><small>← Previous</small><span>{esc(prev["title"])}</span></a>')
    if nxt:
        h.append(f'<a class="nx" href="{esc(nxt["slug"])}.html"><small>Next →</small><span>{esc(nxt["title"])}</span></a>')
    h.append("</nav>")
    return "".join(h)


FINISH = ('<section class="finish"><div><b>Finished this page?</b><span>Mark it done and it shows as complete on the home page.</span></div>'
          '<button type="button" class="btn primary" data-done aria-pressed="false">Mark as done</button></section>')

FOOT = ('<footer class="foot"><div class="wrap"><p>Built from official UPSC papers, 2016–2026.</p>'
        '<p><a href="index.html">All documents</a> · <a href="#top">Back to top</a></p></div></footer>')


def chapter_header(page):
    slug, group, title = page["slug"], page["group"], page["title"]
    illustrations = (
        ("polity|gs2|prelims-gs1", 0), ("international|overview", 1), ("history|mains-gs1", 2),
        ("geo", 3), ("economy|csat", 4), ("environment", 5), ("science|gs3", 6), ("ethics|gs4", 7)
    )
    art = next((i for pattern, i in illustrations if re.search(pattern, slug)), 8)
    meta = page["eyebrow"][:]
    if page.get("qb"):
        _, subject, version = title.split(" · ")
        title = subject.replace("GS ", "General Studies ")
        if title == "CSAT":
            title = "CSAT · Paper II"
        meta.insert(0, version)
    elif group == "concepts":
        title, _, qualifier = title.partition(": ")
        part = re.search(r"(?:Part |[(])([123])", qualifier)
        if part:
            meta.insert(0, "Part " + part.group(1))
    elif group == "current":
        title = title.removeprefix("Current Affairs: ")
    elif group == "trends":
        title = title.removesuffix(": Patterns & Trends")
    return (f'<header class="chapter"><div class="wrap chapter-in"><div>{eyebrow(group, meta)}'
            f'<h1>{esc(title)}</h1><p>{esc(page["desc"])}</p></div>'
            f'<div aria-hidden="true" class="engraving art-{art}"></div></div></header>')


SITE_URL = "https://upsc-2027-desk.vercel.app"


def social_meta(title, desc, slug, kind):
    url = SITE_URL + ("/" if kind == "home" else f"/{slug}.html")
    image = f"{SITE_URL}/assets/upsc-book-2027.png"
    alt = "UPSC Book, Civil Services 2027. Two hikers on a Himalayan trail at sunrise."
    properties = {
        "og:site_name": "UPSC Book",
        "og:type": "article" if kind == "doc" else "website",
        "og:locale": "en_IN",
        "og:url": url,
        "og:title": title,
        "og:description": desc,
        "og:image": image,
        "og:image:type": "image/png",
        "og:image:width": "1200",
        "og:image:height": "630",
        "og:image:alt": alt,
    }
    twitter = {"card": "summary_large_image", "title": title, "description": desc,
               "image": image, "image:alt": alt}
    return (f'<link rel="canonical" href="{esc(url)}">'
            + "".join(f'<meta property="{k}" content="{esc(v)}">' for k, v in properties.items())
            + "".join(f'<meta name="twitter:{k}" content="{esc(v)}">' for k, v in twitter.items()))


def shell(title, desc, group, body, toc="", full=True, slug="", kind="doc", chapter=""):
    mobile_toc = f'<details class="toc-mobile"><summary>On this page</summary>{toc}</details>' if toc else ""
    aside = f'<aside class="rail" aria-label="On this page"><p class="toc-h">On this page</p>{toc}</aside>' if toc else ""
    main = (f'<a id="top"></a>{topbar(group)}{chapter}'
            f'<div class="wrap layout{" has-toc" if toc else ""}"><main class="doc{" home" if kind == "home" else ""}" data-page="{esc(slug)}" data-kind="{kind}" data-title="{esc(title)}">{mobile_toc}{body}</main>{aside}</div>'
            f'{FOOT}<script src="assets/app.js" defer></script>')
    headbits = (f'<title>{esc(title)}</title><meta name="claude:viewport-fit-sides" content="cover">'
                f'<meta name="description" content="{esc(desc)}">{social_meta(title, desc, slug, kind)}'
                '<script>try{document.documentElement.dataset.theme=localStorage.getItem("desk:theme")||"light"}catch(e){}</script>'
                '<link rel="stylesheet" href="assets/style.css">')
    if not full:
        return headbits + main
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            + headbits + '</head><body>' + main + '</body></html>')


def exams_for(slug):
    if slug.startswith("geo-") or "geo-optional" in slug or slug == "trends-geography-optional":
        return "optional"
    if slug.startswith("prelims-") or slug in ("trends-prelims-gs1", "trends-csat") or slug.startswith("concepts-csat"):
        return "prelims"
    if slug.startswith("mains-") or slug.startswith("trends-mains") or slug == "topper-answers" or slug in ("concepts-essay", "concepts-ethics"):
        return "mains"
    if slug.startswith("concepts-geography-society") or slug == "current-history-geography-society-ethics":
        return "prelims mains optional"
    return "prelims mains optional" if slug == "trends-overview" else "prelims mains"


def _text(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def build_search(pages):
    out = []
    for p in pages:
        out += p.get("tp_search", [])
        if p.get("qb"):
            for m in re.finditer(r'<article class="q" id="(q[^"]+)".*?</article>', p["body"], re.S):
                a = m.group(0)
                body = _text(re.split(r'<div class="q-meta">', a)[0])
                tp = re.search(r'<span class="tag">(.*?)</span>', a)
                n = m.group(1)[1:]
                out.append({"k": "q", "t": p["title"], "s": f"Q{n}" + (" · " + _text(tp.group(1)) if tp else ""), "b": body[:600], "u": f'{p["slug"]}.html#{m.group(1)}'})
            continue
        parts = re.split(r'(<h[23] id="[^"]+">.*?</h[23]>)', p["body"])
        head, anchor = p["title"], ""
        for part in parts:
            hm = re.match(r'<h[23] id="([^"]+)">(.*?)</h[23]>', part)
            if hm:
                anchor, head = hm.group(1), _text(hm.group(2))
                continue
            t = _text(re.sub(r'<figure class="chart.*?</figure>', " ", part, flags=re.S))
            if len(t) < 40:
                continue
            out.append({"k": "d", "t": p["title"], "s": head, "b": t[:1400], "u": f'{p["slug"]}.html' + (f"#{anchor}" if anchor else "")})
    return out


def read_mins(text):
    return max(1, round(len(re.findall(r"\w+", text)) / 220))


def practice_rows(pages):
    papers = {}
    extras = []
    for page in pages:
        slug = page["slug"]
        if "-set-" not in slug:
            extras.append(f'<a class="example" href="{slug}.html">{esc(page["title"])} →</a>')
            continue
        key, version = slug.rsplit("-set-", 1)
        papers.setdefault(key, []).append((page, version.upper()))

    artwork = {"prelims-gs1": 0, "prelims-csat": 4, "mains-essay": 8, "mains-gs1": 2,
               "mains-gs2": 0, "mains-gs3": 6, "mains-gs4": 7, "geo-p1": 3, "geo-p2": 1}
    rows = []
    for key, versions in papers.items():
        first = versions[0][0]
        title = first["title"].split(" · ")[1].replace("GS ", "General Studies ")
        if key == "prelims-csat":
            title = "CSAT · Paper II"
        meta = " · ".join(first["chips"][:2])
        links = "".join(
            f'<a href="{page["slug"]}.html" data-slug="{page["slug"]}" aria-label="{esc(title)}, Set {version}" title="{esc(page["desc"])}">'
            f'<span>Set {version}　→</span><span class="it-m"></span></a>' for page, version in versions)
        rows.append(f'<li><i class="spot spot-{artwork.get(key, 8)}"></i>'
                    f'<div><h3>{esc(title)}</h3><small>{esc(meta)}</small></div>{links}</li>')
    return "".join(extras) + '<ul class="items papers">' + "".join(rows) + '</ul>'


def reading_rows(group, pages):
    art = [0, 6, 3] if group == "current" else [1, 0, 4, 2, 0, 6, 7, 8, 3]
    rows = []
    for i, page in enumerate(pages):
        title = page["title"].removeprefix("Current Affairs: ").removesuffix(": Patterns & Trends")
        duration = " · ".join(page["chips"][:1])
        rows.append(f'<li><a href="{page["slug"]}.html" data-slug="{page["slug"]}">'
                    f'<i class="spot spot-{art[i % len(art)]}"></i><span><b>{esc(title)}</b>'
                    f'<span class="it-d">{esc(page["desc"])}</span></span>'
                    f'<span class="it-m">{esc(duration)}</span></a></li>')
    return '<ul class="items readings">' + "".join(rows) + '</ul>'


def main():
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    shutil.copy(os.path.join(ROOT, "tools", "style.css"), os.path.join(OUT, "assets", "style.css"))
    shutil.copytree(os.path.join(ROOT, "tools", "assets"), os.path.join(OUT, "assets"), dirs_exist_ok=True)
    pages = []

    for fn in sorted(os.listdir(DOCS)) if os.path.isdir(DOCS) else []:
        if not fn.endswith(".md"):
            continue
        meta, text = front_matter(open(os.path.join(DOCS, fn), encoding="utf-8").read())
        slug = meta.get("slug") or fn[:-3]
        title = meta.get("title", slug)
        group = meta.get("group", "reference")
        md = markdown.Markdown(extensions=["extra", "toc", "admonition", "sane_lists"],
                               extension_configs={"toc": {"toc_depth": "2-3", "permalink": False}})
        # Some digests use top-level headings for sections below an introduction.
        if not text.lstrip().startswith("# "):
            text = re.sub(r"^# ", "## ", text, flags=re.M)
        body_html = flags(md.convert(charts(text)))
        mins = read_mins(re.sub(r"```(heatmap|bars).*?```", "", text, flags=re.S))
        desc = meta.get("description", "")
        co = topper_callout(slug)
        if co:
            hs = [m.start() for m in re.finditer(r'<h2 id="', body_html)]
            app = re.search(r'<h2 id="appendix', body_html)
            if slug.startswith("trends-"):
                at = app.start() if app else len(body_html)
            else:
                at = hs[1] if len(hs) > 1 else len(body_html)
            body_html = body_html[:at] + co + body_html[at:]
        if not re.search(r"<h1", body_html):
            body_html = f"<h1>{esc(title)}</h1>" + (f'<p class="dek">{esc(desc)}</p>' if desc else "") + body_html
        pages.append(dict(group=group, order=float(meta.get("order", 50)), slug=slug, title=title, desc=desc,
                          chips=[f"{mins} min read"], eyebrow=[f"{mins} min read"], body=body_html,
                          toc=re.sub(r" ?\[(?:unverified|conflict|Wiki-only)\]", "", md.toc) if md.toc_tokens else ""))

    for fn in sorted(os.listdir(QB)) if os.path.isdir(QB) else []:
        if not fn.endswith(".json"):
            continue
        try:
            d = json.load(open(os.path.join(QB, fn), encoding="utf-8"))
        except Exception as e:
            print("BAD QB", fn, e, file=sys.stderr)
            continue
        slug = fn[:-5]
        d["_slug"] = slug
        group = "qb-prelims" if d.get("exam") == "prelims" else "qb-mains"
        title = d.get("title", slug)
        nq = sum(len(s.get("questions", [])) for s in d.get("sections", []))
        desc = d.get("description") or f"{nq} questions"
        unit = "topics" if d.get("paper", "").lower() == "essay" else "questions"
        chips = [f"{nq} {unit}", d.get("time", ""), f'{d["max_marks"]} marks' if d.get("max_marks") else ""]
        pages.append(dict(group=group, order=float(d.get("order", 50)), slug=slug, title=title, desc=desc,
                          chips=[c for c in chips if c], eyebrow=[c for c in chips if c], body=render_qb(d), toc="", qb=True))

    lib = topper_library()
    if lib:
        pages.append(lib)
    if os.path.isdir(TOP_IMG):
        shutil.copytree(TOP_IMG, os.path.join(OUT, "assets", "toppers"), dirs_exist_ok=True)

    for g in GROUPS:
        items = sorted([p for p in pages if p["group"] == g[0]], key=lambda p: (p["order"], p["title"]))
        for i, p in enumerate(items):
            pg = pager(items[i - 1] if i else None, items[i + 1] if i + 1 < len(items) else None)
            if p.get("qb"):
                body = f'<div class="qb">{p["body"]}{pg}</div>'
            else:
                body = re.sub(r'^<h1.*?</h1>(?:<p class="dek">.*?</p>)?', "", p["body"], count=1) + FINISH + pg
            open(os.path.join(OUT, p["slug"] + ".html"), "w", encoding="utf-8").write(
                shell(p["title"], p["desc"], p["group"], body, p["toc"], slug=p["slug"], chapter=chapter_header(p),
                      kind=("prelims" if p["group"] == "qb-prelims" else "mains") if p.get("qb") else "doc"))

    # Home page
    cards = []
    for g, label, blurb, _ in GROUPS:
        items = sorted([p for p in pages if p["group"] == g], key=lambda p: (p["order"], p["title"]))
        if not items:
            continue
        rows_html = [
            f'<li data-ex="{exams_for(p["slug"])}"><a href="{esc(p["slug"])}.html" data-slug="{esc(p["slug"])}"><span class="it-t">{esc(p["title"])}</span><span class="it-d">{esc(p["desc"])}</span>'
            f'<span class="it-m">{"".join(f"<span class=pill>{esc(c)}</span>" for c in p["chips"][:2])}</span></a></li>' for p in items]
        if g == "concepts":
            label = "Subject guides"
            grouped = {}
            for page, row in zip(items, rows_html):
                subject = page["title"].split(":")[0]
                grouped.setdefault(subject, []).append(row)
            lis = "".join(
                f'<details class="subject" name="subject"><summary><i class="spot spot-{i}"></i>'
                f'<span>{esc(subject)}<small>{len(rows)} {"guides" if len(rows) > 1 else "guide"}</small></span></summary>'
                f'<ul class="items">{"".join(rows)}</ul></details>'
                for i, (subject, rows) in enumerate(grouped.items()))
            content = f'<div class="subjects">{lis}</div>'
        elif g in ("qb-prelims", "qb-mains"):
            label = "Predicted papers"
            content = practice_rows(items)
        elif g in ("trends", "current"):
            label = "Past papers · 2016–2026" if g == "trends" else "Subject digests"
            content = reading_rows(g, items)
        else:
            content = f'<p>{esc(blurb)}</p><ul class="items">{"".join(rows_html)}</ul>'
        cards.append(f'<section class="grp" id="{g}"><h2>{esc(label)}</h2>{content}</section>')
    with open(os.path.join(ROOT, "tools", "index_hero.html"), encoding="utf-8") as template:
        template_html = template.read()
        home = template_html.replace("{{sections}}", "".join(cards))
    idx = shell("UPSC Book · Civil Services 2027", "Practice papers, trend analysis and subject guides for UPSC CSE 2027.", None,
                home, slug="index", kind="home")
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as output:
        output.write(idx)
    saved = template_html.split("</section>", 1)[0].replace("Study library", "Saved questions") + "</section>"
    saved += '<div id="saved-list"></div>'
    open(os.path.join(OUT, "saved.html"), "w", encoding="utf-8").write(
        shell("Saved questions", "Your revision list.", "saved", saved, slug="saved", kind="saved"))
    shutil.copy(os.path.join(ROOT, "tools", "app.js"), os.path.join(OUT, "assets", "app.js"))
    idxs = build_search(pages)
    json.dump(idxs, open(os.path.join(OUT, "assets", "search.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"built {len(pages)} pages + index + saved into {OUT}; search entries {len(idxs)}")


if __name__ == "__main__":
    main()
