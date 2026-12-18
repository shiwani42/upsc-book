# Work area: conventions every agent follows

> **Refreshing news or building new question sets?** Follow `work/SOP.md` step by step. This README covers file formats only.

Project root: repository root (`.`)

| Folder | What goes there |
|---|---|
| prelims/<year>/, mains/<year>/ | Official PDFs (read-only source). Every year has a manifest.csv. |
| text/prelims/, text/mains/ | OCR text, one file per paper. `=== PAGE NNN ===` marks each page. Hindi pages come out as junk; ignore them. |
| work/questions/ | Clean, tagged question records (JSONL), one file per paper and year. |
| work/analysis/ | Working notes and stats per paper. |
| work/current_affairs/ | Sourced news digests by domain. |
| work/docs/ | FINAL Markdown documents that become web pages. |
| work/qb/ | FINAL question-bank JSON files that become web pages. |
| tools/build_site.py | Turns work/docs and work/qb into site/*.html. |

Temporary page images used during OCR review are local working files and are not part of the repository.

## 1. Question records: work/questions/<exam>_<paper>_<year>.jsonl

One JSON object per line:

```json
{"exam":"prelims","paper":"GS1","year":2024,"qno":17,
 "text":"Consider the following statements: ... Which of the statements given above is/are correct?",
 "statements":["...","..."],
 "options":{"a":"1 only","b":"2 only","c":"Both 1 and 2","d":"Neither 1 nor 2"},
 "answer":"c","answer_source":"official|coaching-consensus|own",
 "subject":"Polity","topic":"Parliament","subtopic":"Money Bills",
 "qtype":"statements-correct|how-many|pairs-how-many|statement-explanation|match|direct|chronology|map",
 "nature":"static|current|hybrid","ca_hook":"short note if current/hybrid",
 "difficulty":"easy|moderate|hard"}
```

For Mains, drop options and answer, and add `"marks":10,"words":150,"directive":"Discuss|Critically examine|Analyse|Examine|Evaluate|Comment|Elucidate|..."`. Use `"subparts":[{"label":"(a)","text":"...","marks":10}]` where the paper has them. Essay: `"section":"A|B"`. GS4: `"section":"A|B"`; case studies keep the full text. Geography optional: `"paper":"GeoP1|GeoP2"`, keeping sub-part marks and any map item.

The subject vocabulary must stay consistent across agents:
- Prelims GS1: Polity, History-Ancient, History-Medieval, History-Modern, Art & Culture, Geography-India, Geography-World, Geography-Physical, Environment & Ecology, Economy, Science & Technology, International Relations, Government Schemes & Social Issues, Current Affairs-Misc.
- CSAT: Reading Comprehension, Quantitative Aptitude, Logical Reasoning, Data Interpretation, Decision Making.
- Mains GS: the syllabus heading the question belongs to, e.g. "GS2: Indian Constitution", "GS3: Environment".

## 2. Final documents: work/docs/<slug>.md

Start with front matter:

```
---
title: Polity: Concept Guide
group: concepts        # qb-prelims | qb-mains | trends | concepts | current | reference
order: 20              # lower comes first within its group
description: One plain sentence for the home-page card.
---
```

Then write normal Markdown: headings (## and ###), tables, lists, `> blockquote` for quoted past questions, and admonitions (`!!! tip "Exam tip"`, `!!! note`, `!!! warning`). `<details markdown="1"><summary>…</summary> … </details>` collapses long material. Don't add an H1; the title becomes the H1.

Charts are fenced JSON blocks:

```heatmap
{"title":"Questions per subject, Prelims GS1","cols":[2016,2017],"rows":["Polity","Economy"],"values":[[15,12],[18,9]],"unit":" Qs","note":"Optional caption"}
```
```bars
{"title":"Share of current-affairs-linked questions","labels":["2016","2017"],"values":[40,35],"unit":"%"}
```

Phone readers: keep tables to 5 columns or fewer where you can (wider tables scroll sideways inside their own box), keep paragraphs short, and don't use raw HTML layouts.

## 3. Question banks: work/qb/<slug>.json

```json
{"exam":"prelims|mains","paper":"GS1","set":"A","order":10,
 "title":"Prelims 2027 · GS Paper I · Set A",
 "description":"100 predicted MCQs with answer key and rationale.",
 "code":"PREDICTED SET A · CSE (P) 2027",
 "paper_title":"General Studies Paper I",
 "subtitle":"Civil Services (Preliminary) Examination, 2027 · Predicted",
 "time":"Two Hours","max_marks":200,
 "instructions":["...", "..."],
 "sections":[{"name":"","note":"","questions":[
   {"no":1,"text":"Consider the following statements:\n\n1. ...\n2. ...\n\nWhich of the statements given above is/are correct?",
    "options":{"a":"1 only","b":"2 only","c":"Both 1 and 2","d":"Neither 1 nor 2"},
    "answer":"a","explanation":"Markdown: why each statement is right or wrong.",
    "topic":"Polity · Parliament","confidence":"high|medium|low",
    "why":"Markdown: the PYQ pattern and current-affairs hook that make this likely.",
    "related_pyq":["2023 Q14: ..."],"sources":["https://..."]}
 ]}],
 "notes":"Markdown shown at the end: how the set was built, what it covers."}
```

Mains questions use `"marks"` and `"words"` (or `"subparts"`) plus `"answer_outline"` (a Markdown skeleton: intro, body points, examples and data, way forward, conclusion) instead of options and answer. Text fields are Markdown, so use a blank line (`\n\n`) between statements so each lands on its own line. Match UPSC's real cover instructions, timings, marks and wording exactly as they appear in recent papers.
