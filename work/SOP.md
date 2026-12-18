# SOP: refreshing current affairs and building predicted question sets

This is the standard procedure for every refresh of the UPSC 2027 Desk: new current-affairs digests, swaps inside existing sets, new sets (C, D, …), topper-answer matching, build, deploy. Follow it step by step, so every future set is built and checked the same way as Sets A and B. `work/README.md` holds the file formats (question records, docs, question-bank JSON); this file holds the process.

Last revised: 18 Dec 2026, after the first refresh (news from 20 Nov to 18 Dec 2026).

---

## 0. When to run a refresh

| When | What to run | Why |
|---|---|---|
| Monthly, around the 18th | Steps 1–3: a delta digest and an impact check. Step 4 only if the decision rule says so. | Keeps the digests and outlines current. Cheap. |
| Early Feb 2027, after the Economic Survey and Union Budget (1 Feb) | Full delta. Swap stale Prelims economy items. Consider **Prelims Set C**. | Budget and Survey facts are the biggest single Prelims source each year. |
| Mar–Apr 2027 | Final Prelims refresh. The Prelims news window ends about 2–3 months before the exam (23 May 2027). | Last chance to change answer keys before aspirants sit full mocks. |
| June–July 2027, after Prelims | Mains refresh: delta digest, then **Mains Set C** for GS1–GS4 and Essay. Re-match topper answers (step 6). | The Mains window runs to about a month before Mains (from 20 Aug 2027). |
| Whenever UPSC changes the format | Re-run the format analysis (`work/analysis/*_format.md`) before anything else. | Sets must copy the real paper exactly. |

---

## 1. Delta digest (news since the last refresh)

**Inputs**
- The three base digests in `work/current_affairs/`:
  - `polity_governance_ir.md`
  - `economy_st_environment_security.md`
  - `history_geography_society_ethics.md`
- Their verification-gap sections.
- Earlier deltas in `work/current_affairs/updates/`.

**Output:** one file per domain, named `work/current_affairs/updates/<YYYY-MM-DD>_<domain>.md`, using the same three domains.

**How**
1. Run one research agent per domain, in parallel. Give each agent:
   - the exact window: from the previous refresh date to today;
   - the base digest's item format;
   - the base digest's gap list;
   - the current sets index (step 2).
2. **Item format** (the same as the base digests):
   - an ID with a `-U` suffix, so it never collides with base IDs: `PG-U1`, `EC-U1`, `AG-U1`, `ST-U1`, `EN-U1`, `IS-U1`, `HG-U1`;
   - the date;
   - 3–6 factual bullets;
   - the syllabus link;
   - a Prelims angle;
   - a Mains angle, phrased as a UPSC-style question;
   - source URLs.
3. **Reliability tags** (the same meaning everywhere):
   - `[unverified]`: one secondary source, or the source couldn't be checked.
   - `[secondary]`: an exam-prep or trade site only.
   - `[wiki]`: Wikipedia only.
   - `[bg]`: background knowledge that wasn't re-checked.
   - Untagged: checked against the listed sources.
4. **Sources:**
   - Prefer primary sources: PRS, PIB, RBI, MoSPI, MEA, ISRO, UNFCCC, UNESCO, IMD, court websites.
   - PIB often returns 403. Confirm through a second outlet and say so.
5. **Each delta file ends with four sections:**
   - **Resolved gaps:** for each item in the previous gap list, whether it's now resolved, with a source.
   - **Impact on existing predicted sets:**
     - *Stale/wrong*: questions to fix. Prelims answer keys come first.
     - *Now stronger*: questions whose likelihood rose.
     - *New gaps*: themes with no question yet, with their paper and PYQ slot.
   - **Recommendation**, in 3–6 lines.
   - **A new gap list** for the next refresh.

**Rule:** never invent a fact, figure or date. If an agent can't verify something, it tags it or leaves it out.

---

## 2. Impact check against the existing sets

1. **Snapshot every question** with its topic, confidence and text. Save it as `work/current_affairs/updates/sets_index_<YYYY-MM-DD>.md`. Build it with the snippet below; it's the same code that produced `sets_index_2026-11-20.md`.
   ```bash
   python3 - <<'EOF'
   import json,glob,os,re
   out=[]
   for f in sorted(glob.glob('work/qb/*.json')):
       d=json.load(open(f)); out.append(f'\n## {os.path.basename(f)[:-5]}')
       for s in d['sections']:
           for q in s['questions']:
               t=q.get('text') or ' / '.join(sp.get('text','') for sp in q.get('subparts',[]))
               out.append(f"- Q{q['no']} [{q.get('topic','')}] ({q.get('confidence','')}) {re.sub(r'\s+',' ',t)[:170]}")
   open('work/current_affairs/updates/sets_index_TODAY.md','w').write('\n'.join(out))
   EOF
   ```
2. **Merge the three "Impact" sections** into one table: slug#Q, type (stale / stronger / gap), the change, and the fix.
3. **Treat every Prelims answer key flagged as wrong as a blocker.** Fix it before the next deploy, even if nothing else changes.

---

## 3. Decision rule: swap, add a set, or wait

Count the *new gaps* with exam value: a recurring PYQ slot plus a verified news hook. Count them per paper, then apply the first row that fits:

| Situation | Action |
|---|---|
| Any Prelims key or stated fact is now wrong | **Fix it in place now.** Record the fix in the set's `notes` changelog (step 4c). |
| Fewer than 4 new gaps for a paper, or the window is under 6 weeks | **Targeted swaps.** Replace the weakest *low*-confidence questions in A or B with the new ideas. Keep each set's paper shape. Update the outlines of *stale* questions. |
| 4–7 new gaps for a paper | Swaps, plus list the rest under "Next set candidates" in the delta file. |
| 8 or more new gaps for a paper, **or** a scheduled big event (Budget/Survey for Prelims, post-Prelims for Mains) | **Build a new set (C, D, …)** for that paper (step 4). |
| The news delta is thin | **Wait.** Record "no change" with the date in the delta file. |

Don't make a new set just to have more questions. A set only earns its place by covering ideas that A and B don't. The checker in step 5 flags overlaps.

---

## 4. Building a set or swapping questions

### 4a. Inputs every question must draw on (the same three as Sets A and B)

1. **The recurring slot pattern** from the 2016/2019–2026 PYQ analysis:
   - `work/analysis/<paper>_notes.md` and `*_stats.json`;
   - for Prelims, `prelims_GS1_blueprint.json`;
   - the Trends pages.
2. **The near-repeat cycle and the "due" list:** themes that come back every 4–6 years, and those not asked for a while.
3. **A verified current-affairs hook** from a base digest or delta, cited by item ID (`ca_id` in the blueprint, `sources` in the question).

**No question may rest on a fact tagged `[unverified]`, `[conflict]` or `[Wiki-only]`.** The checker blocks these tags.

### 4b. Paper shapes (copy them exactly; the source is `work/analysis/*_format.md`)

| Paper | Questions | Marks | Fixed layout |
|---|---|---|---|
| Prelims GS1 | 100 MCQs | 200; −⅓ (0.66) for a wrong answer | Subject counts and formats follow `prelims_GS1_blueprint.json` and the format mix (statements, how-many, pairs, match, direct). Answer key spread: each letter within ±5% of 25%. |
| Prelims CSAT | 80 | 200; qualifying mark 66 | About 26 RC, 31 quantitative, 6 data sufficiency, 13 reasoning and 4 decision-making items. **Every maths and reasoning key brute-force verified by script.** Include a pass map. |
| Mains GS1 | 20 | 250 | Q1–10: 10 marks, 150 words. Q11–20: 15 marks, 250 words. History Q1–3 + Q11–13; geography Q4–7 + Q14–17; society after that. Ancient India at Q1. |
| Mains GS2 | 20 | 250 | Polity Q1–5 + Q11–15; governance and social justice Q6–8 + Q16–18; IR Q9–10 + Q19–20. |
| Mains GS3 | 20 | 250 | The economy, agriculture, S&T, environment, disaster and security blocks in `mains_GS3_format.md`. |
| Mains GS4 | 12 | 250 | Section A: 13 sub-questions of 10 marks, with a thinkers block (usually 2 Indian, 1 Western). Section B: 6 case studies of 20 marks. |
| Essay | 8 topics | 250 (2 × 125) | Section A Q1–4, Section B Q5–8. Short aphorism or quotation topics (about 8 words), no author shown. Balance the theme families as described in the Essay set notes. |
| Geography optional | 8 per paper | 250 answered (400 printed) | Q1 and Q5 compulsory. Map item in Paper II. |

Cover `code`, `instructions`, `time` and `max_marks` are copied verbatim from the latest real paper. Change them only if UPSC changes them.

### 4c. Fields and conventions

- **Slug:** `<exam>-<paper>-set-<letter>`. Set C of Mains GS3 is `mains-gs3-set-c.json`.
- **`order`:** the next number after the paper's last set. GS3 Set C is `42` (A is 40, B is 41).
- **`title`, `code`:** for example "Mains 2027 · GS Paper III · Set C" and "PREDICTED SET C · CSE (M) 2027".
- **Every question carries:**
  - `topic` ("Subject · subtopic");
  - `confidence` (`high` / `medium` / `low`, with the meanings below);
  - `why`: the PYQ pattern plus the news hook;
  - `related_pyq`;
  - `sources`.
  - Prelims questions also carry `options`, `answer` and an `explanation` covering every statement.
  - Mains questions also carry `marks`/`words` or `subparts`, and an `answer_outline` (intro, body, examples and data, way forward, conclusion).
- **What the confidence labels mean:**
  - *High*: a recurring slot plus a major news hook.
  - *Medium*: either the pattern or the hook is weaker.
  - *Low*: a deliberate coverage bet.
- **Complementary sets:** no idea repeats across the sets of one paper, and the highest-probability ideas are spread across them.
- **Changelog:** for any in-place change, add one line at the end of `notes`: `**Updated 18 Dec 2026:** Q7 replaced (reason; delta item ID).` Aspirants who already wrote the old question can see what changed.

### 4d. Who writes what

- Run one agent per paper.
- Each agent gets:
  - this SOP;
  - the paper's format and notes files;
  - the relevant digests and deltas;
  - the sets index, with the instruction "do not repeat these ideas".
- Prelims GS1 is written in subject parts in `work/qb_parts/*.jsonl`, then joined with `tools/assemble_prelims_gs1.py`.
- A second agent reviews each new set. It checks facts against the cited sources, Prelims keys and the paper shape, and writes its findings to the scratchpad. The main session applies the fixes.

---

## 5. Checks before building

```bash
python3 -I tools/validate_qb.py .        # must end with 0 errors
```

The checker covers:
- paper shape (question count, marks total);
- required fields;
- confidence values;
- Prelims option and key format, and the answer-key spread;
- unverified tags inside questions;
- likely duplicate ideas across the sets of a paper.

It doesn't check CSAT duplicates, because CSAT reuses templates. Check those by hand.

Also do these by hand:
- Read 5 random questions per new set in the built page.
- Re-solve every new CSAT item with a script.

---

## 6. Topper answers for new or changed Mains questions

This pipeline lives in `tools/toppers/`; the overview is in the project memory. For new Mains sets or swapped questions:

1. Run `python3 tools/toppers/match.py` (without `-I`, because it needs sklearn from the user site). It rebuilds `work/toppers/candidates.json` for every Mains unit.
2. Have agents choose a pick and a level (`close` / `related` / `area`) for the new units. Add them to `work/toppers/picks_*.json`. Leave existing picks alone unless the question changed.
3. Run `python3 tools/toppers/match.py --final`, then `nice python3 tools/toppers/render_pages.py`.
4. **Notes for answers not used before:** run the annotate brief (schema: id, question, show, pages, structure, strengths, gaps, check). Save them to `work/toppers/notes/<batch>.json`.
5. Make sure every answer in `pages.json` has notes and none has `show:false`:
   ```bash
   python3 -c "import json,glob;n={x['id']:x for f in glob.glob('work/toppers/notes/*.json') for x in json.load(open(f))};p=json.load(open('work/toppers/pages.json'));print('no notes:',[k for k in p if k not in n]);print('hidden but used:',[k for k in p if n.get(k,{}).get('show') is False])"
   ```
   If an answer is `show:false`, swap the pick for the next candidate in `candidates.json` and rerun steps 3–5.
6. **New topper copies:** NEXT IAS publishes new copies after each result. To add them, re-pull its API (see memory), download, then run `ocr_index.py` → `parse_heads.py` → `catalog.py` → `match.py`.

---

## 7. Build, check on a phone, deploy

```bash
cd /home/shiwani/a/upsc
python3 tools/build_site.py .                 # "built N pages + index + saved"
python3 -m http.server 8765 --bind 127.0.0.1 --directory site   # look at it locally
bash tools/deploy_vercel.sh                   # copies site/ -> deploy/, wraps index, deploys
```

**Checks before deploying:**
- At 390 px wide (phone), open a new set:
  - the timer starts;
  - Mark written opens the topper block;
  - the outlines open;
  - for Prelims, the score works.
- The home page lists the new set in the right group and order.
- The "Mains" and "Prelims" filters work.
- Search finds a new question.

**After deploying, always confirm it went live.** On 18 Dec 2026 the first run of the script did not reach production. Then check:

```bash
for u in "" topper-answers.html <new-slug>.html; do curl -s -o /dev/null -w "%{http_code} /$u\n" https://upsc-2027-desk.vercel.app/$u; done
```

Every URL must return 200. If one returns 404, run `cd deploy && vercel deploy --prod --yes` again and recheck.

---

## 8. Record what was done

- Keep the delta files in `work/current_affairs/updates/`, plus the sets index snapshot.
- Put the changelog lines in each changed set's `notes`.
- Add one dated line to the project memory saying what changed and what is due next.
- Tell the user which questions changed. Students may have written the old versions.
