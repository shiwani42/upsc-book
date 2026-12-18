"""Pick, for every predicted Mains question, the topper answer that is closest in topic.

usage: python3 -I match.py
reads  reference/topper_copies/{index_gs.json, essays.json, catalog.json}, work/qb/mains-*.json,
       work/questions/mains_GS*_*.jsonl
writes work/toppers/matches.json  {"<set slug>": {"<q no><label>": [answer ids]}}
       work/toppers/answers.json  {answer id: {pdf, start, end, text, paper, subject, ...}}
"""
import collections, glob, json, os, re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[2]
TC = f'{ROOT}/reference/topper_copies'
OUT = f'{ROOT}/work/toppers'
os.makedirs(OUT, exist_ok=True)
cat = json.load(open(f'{TC}/catalog.json'))

# ---------- topper answers ----------
answers = {}
for r in json.load(open(f'{TC}/index_gs.json')):
    meta = cat.get(r['pdf'])
    if not meta:
        continue
    aid = f"{r['pdf'][:-4]}#{r['seq']}"
    case = meta['paper'] == 'GS4' and ((r['marks'] or 0) >= 20 or (r['words'] >= 250 and r['seq'] > 8))
    answers[aid] = dict(r, paper=meta['paper'], rank=meta['rank'], case=case)
essays = json.load(open(f'{TC}/essays.json')) if os.path.exists(f'{TC}/essays.json') else []
for e in essays:
    meta = cat.get(e['pdf'])
    if not meta or not e.get('title'):
        continue
    aid = f"{e['pdf'][:-4]}#e{e['start']}"
    answers[aid] = {'pdf': e['pdf'], 'seq': 0, 'qno': 0, 'text': e['title'], 'words': 1200, 'marks': 125,
                    'start': e['start'], 'end': e['end'], 'paper': 'ESSAY', 'rank': meta['rank'], 'case': False,
                    'theme': e.get('theme', '')}


def toks(s):
    return set(re.findall(r'[a-z]{3,}', s.lower()))


# drop repeats of the same test question, keeping the best-ranked topper
by_paper = collections.defaultdict(list)
for aid, a in answers.items():
    by_paper[a['paper']].append(aid)
dupes = set()
for paper, ids in by_paper.items():
    ids.sort(key=lambda i: (answers[i]['rank'], i))
    seen = []
    for i in ids:
        t = toks(answers[i]['text'])
        if len(t) < 4:
            dupes.add(i)
            continue
        if any(len(t & s) / len(t | s) >= 0.6 for s in seen):
            dupes.add(i)
            continue
        seen.append(t)
for i in dupes:
    del answers[i]

# ---------- syllabus subject for each topper answer (nearest past questions) ----------
pyq = []
for f in glob.glob(f'{ROOT}/work/questions/mains_GS*_*.jsonl'):
    for line in open(f):
        q = json.loads(line)
        pyq.append(q)

# ---------- predicted questions ----------
units = []  # (set slug, key, paper, text, topic, is_case)
for f in sorted(glob.glob(f'{ROOT}/work/qb/mains-*-set-*.json')):
    slug = os.path.basename(f)[:-5]
    d = json.load(open(f))
    paper = d['paper'].upper()
    for sec in d['sections']:
        for q in sec['questions']:
            topic = q.get('topic', '')
            if paper == 'GS4' and not q.get('text') and q.get('subparts'):
                for sp in q['subparts']:
                    lab = re.sub(r'\W', '', sp.get('label', ''))
                    units.append((slug, f"{q['no']}{lab}", paper, sp['text'], sp.get('topic', ''), False))
            else:
                extra = ' '.join(sp.get('text', '') for sp in q.get('subparts', []))
                units.append((slug, str(q['no']), paper, q.get('text', '') + ' ' + extra, topic,
                              paper == 'GS4' and (q.get('marks') or 0) >= 20))

corpus = [a['text'] + ' ' + a.get('theme', '') for a in answers.values()] + [u[3] + ' ' + u[4] for u in units] + \
         [q['text'] for q in pyq]
vec = TfidfVectorizer(stop_words='english', sublinear_tf=True, ngram_range=(1, 2), min_df=1,
                      token_pattern=r'(?u)\b[a-zA-Z][a-zA-Z\-]{2,}\b')
vec.fit(corpus)

aids = list(answers)
A = vec.transform([answers[i]['text'] + ' ' + answers[i].get('theme', '') for i in aids])
P = vec.transform([q['text'] for q in pyq])

simAP = cosine_similarity(A, P)

# some copies are labelled with the wrong paper (e.g. an "Anubhav" GS IV test holding GS II questions):
# take each copy's paper from the majority vote of its answers' nearest past questions
ETH = re.compile(r'ethic|moral|integrity|value|virtue|conscien|emotion|attitude|probity|compassion|empathy|'
                 r'honest|dilemma|tolerance|aptitude|philosoph|gandhi|kant', re.I)
votes = collections.defaultdict(collections.Counter)
eth = collections.defaultdict(list)
for k, i in enumerate(aids):
    if answers[i]['paper'] == 'ESSAY':
        continue
    eth[answers[i]['pdf']].append(bool(ETH.search(answers[i]['text'])))
    top = [j for j in simAP[k].argsort()[::-1] if pyq[j]['paper'] != 'GS4'][:5]
    for j in top:
        votes[answers[i]['pdf']][pyq[j]['paper']] += simAP[k][j]
for pdf, v in votes.items():
    label = cat[pdf]['paper']
    share = sum(eth[pdf]) / max(1, len(eth[pdf]))
    if label == 'GS4':
        if share >= 0.25:
            continue  # ethics vocabulary overlaps GS II, so trust the label unless ethics words are rare
        new = v.most_common(1)[0][0]
    elif share >= 0.5:
        new = 'GS4'
    else:
        best, w = v.most_common(1)[0]
        if best == label or w <= 1.6 * v.get(label, 0):
            continue
        new = best
    print(f'paper relabel: {pdf} {label} -> {new}')
    for i in aids:
        if answers[i]['pdf'] == pdf:
            answers[i]['paper'] = new
            answers[i]['case'] = new == 'GS4' and answers[i]['case']

# subject by nearest PYQs of the same paper
for k, i in enumerate(aids):
    a = answers[i]
    if a['paper'] in ('ESSAY',):
        a['subject'] = 'Essay · ' + a.get('theme', '')
        continue
    if a['case']:
        a['subject'] = 'GS4: Case Study'
        continue
    idx = [j for j in simAP[k].argsort()[::-1] if pyq[j]['paper'] == a['paper']
           and 'Case' not in pyq[j]['subject']][:7]
    vote = collections.Counter()
    for j in idx:
        vote[pyq[j]['subject'].split(' + ')[0]] += simAP[k][j]
    a['subject'] = vote.most_common(1)[0][0] if vote else a['paper']

# ---------- match ----------
# Stage 1 (default): write the 10 best candidates per predicted question to candidates.json.
# Stage 2 (--final): read picks.json (chosen by a reviewer from those candidates) and write matches.json.
import sys
U = vec.transform([u[3] + ' ' + u[4] + ' ' + u[4] for u in units])
simUA = cosine_similarity(U, A)
cands = {}
for k, (slug, key, paper, text, topic, is_case) in enumerate(units):
    want_subject = None
    if paper in ('GS1', 'GS2', 'GS3'):
        parts = [p.strip() for p in topic.split(' · ')]
        sub = parts[1] if parts[0] == 'GS3' else parts[0]
        want_subject = sub if sub.startswith('GS') else f'{paper}: {sub}'
    scored = []
    for j, i in enumerate(aids):
        a = answers[i]
        if a['paper'] != paper:
            continue
        if paper == 'GS4' and a['case'] != is_case:
            continue
        scored.append((simUA[k][j] + (0.05 if want_subject and a['subject'] == want_subject else 0), i))
    scored.sort(reverse=True)
    top = [i for _, i in scored[:7]]
    same = [i for s_, i in scored if answers[i]['subject'] == want_subject and i not in top][:3]
    cands[f'{slug}#{key}'] = {'paper': paper, 'topic': topic, 'question': text.strip(),
                              'candidates': [{'id': i, 'text': answers[i]['text'][:260], 'subject': answers[i]['subject'],
                                              'air': answers[i]['rank']} for i in top + same]}

if '--final' not in sys.argv:
    json.dump(cands, open(f'{OUT}/candidates.json', 'w'), indent=1, ensure_ascii=False)
    json.dump(answers, open(f'{OUT}/answers.json', 'w'), indent=0, ensure_ascii=False)
    print('topper answers after de-dup:', len(answers), '| by paper:',
          dict(collections.Counter(a['paper'] for a in answers.values())))
    print('units with candidates:', len(cands))
    sys.exit(0)

picks = {}
for f in sorted(glob.glob(f'{OUT}/picks*.json')):
    picks.update(json.load(open(f)))
matches = collections.defaultdict(dict)
stats = collections.Counter()
for uk, c in cands.items():
    slug, key = uk.split('#')
    p = picks.get(uk)
    if not p or not p.get('id') or p['id'] not in answers:
        stats['none'] += 1
        continue
    stats[p.get('level', 'area')] += 1
    matches[slug][key] = [{'id': p['id'], 'level': p.get('level', 'area')}]
    answers[p['id']].setdefault('used_by', []).append(uk)
json.dump(matches, open(f'{OUT}/matches.json', 'w'), indent=1)
json.dump(answers, open(f'{OUT}/answers.json', 'w'), indent=0, ensure_ascii=False)
print('match levels:', dict(stats), '| distinct answers used:', sum(1 for a in answers.values() if a.get('used_by')))
