"""Turn page-header OCR into a question index for each GS topper copy.

usage: python3 -I parse_heads.py OCR_DIR OUT.json
Each record: {pdf, qno, text, marks, words, start, end, pages}
start/end are 1-based PDF pages holding that answer.
"""
import json, os, re, sys

ocr_dir, out_path = sys.argv[1], sys.argv[2]

WORDS = set()
for path in ('/usr/share/dict/american-english', '/usr/share/dict/british-english'):
    if os.path.exists(path):
        WORDS |= {w.strip().lower() for w in open(path, errors='ignore')}
WORDS |= {'india', 'indian', 'upsc', 'gst', 'ngos', 'covid', 'msp', 'sdgs', 'g20', 'brics', 'isro',
          'niti', 'aayog', 'rbi', 'gdp', 'mgnrega', 'msme', 'msmes', 'ai', 'quad', 'asean', 'wto'}

# "(Answer in 150 words) 10 marks"  |  "(10 Marks, 150 Words)"  |  "(Answer in 250 words)"
MARK_RES = [
    re.compile(r'\(?\s*answer\s+in\s+(\d{3})\s*words?\s*\)?\s*[,.]?\s*(\d{1,2})?\s*marks?', re.I),
    re.compile(r'\(\s*(\d{1,2})\s*marks?\s*[,;]?\s*(\d{3})\s*words?\s*\)', re.I),
    re.compile(r'\(?\s*answer\s+in\s+(\d{3})\s*words?\s*\)?', re.I),
]
JUNK = re.compile(r'next\s*i[ar]s|candidates?\s+must|write\s+on\s+this|margin|insights|^\W*pg\s*\d|'
                  r'question[- ]cum|do\s+not\s+write|space\s+for', re.I)


def english_ratio(line):
    toks = re.findall(r"[A-Za-z][A-Za-z'\-]+", line)
    if len(toks) < 2:
        return 0.0, len(toks)
    ok = sum(1 for t in toks if t.lower().strip("'-") in WORDS)
    return ok / len(toks), len(toks)


HINDI_MARK = re.compile(r'\(\s*(10|15|20)\s*[^\s,()]{0,6}\s*[,.]\s*([12][56]0)\s*[^\s()]{0,6}\s*\)')
HINDI_MARK2 = re.compile(r'\(\s*([12][56]0)\s*[^\s,()]{0,6}\s*[,.]\s*(10|15|20)\s*[^\s()]{0,6}\s*\)')


def marker(text):
    """Return (match, words, marks, kind). kind 'en' = English marks line ends the question;
    'hi' = only the Hindi marks line was read, so the English question follows it."""
    for i, rx in enumerate(MARK_RES):
        m = rx.search(text)
        if m:
            if i == 0:
                return m, int(m.group(1)), int(m.group(2) or 0), 'en'
            if i == 1:
                return m, int(m.group(2)), int(m.group(1)), 'en'
            return m, int(m.group(1)), 0, 'en'
    m = HINDI_MARK.search(text)
    if m:
        return m, int(m.group(2)[0] + '50'), int(m.group(1)), 'hi'
    m = HINDI_MARK2.search(text)
    if m:
        return m, int(m.group(1)[0] + '50'), int(m.group(2)), 'hi'
    return None, 0, 0, ''


def trim_lead(q):
    """Drop OCR'd Hindi/margin junk before the first run of three real English words."""
    toks = q.split(' ')
    for i in range(len(toks)):
        run = toks[i:i + 3]
        if len(run) == 3 and all(re.sub(r"[^a-z]", "", t.lower()) in WORDS for t in run):
            # step back over a leading quote/capitalised name glued to the run
            j = i
            while j > 0 and re.match(r'^[“"‘\'(]?[A-Z][\w.\-’\']*$', toks[j - 1]) and len(toks[j - 1]) > 1:
                j -= 1
                if i - j >= 3:
                    break
            return ' '.join(toks[j:])
    return q


def question_text(text, m, kind='en'):
    if kind == 'hi':
        q = re.sub(r'\s+', ' ', text[m.end():]).strip()
        return trim_lead(q).strip(' |;:-—_.,')
    head = text[:m.start()]
    # the Hindi version ends with its own marks line, e.g. "(150 शब्दों ...) 10 अंक", which OCRs as
    # "(150 eral H TER ase) 10 sia": everything after the last one is the English question
    hm = list(re.finditer(r'[12][56]0\s*[^()\n\d]{0,40}\)\s*[1-2]?\d?\s*[^\sA-Z]{0,8}', head))
    hm = [x for x in hm if not re.search(r'words?', x.group(0), re.I)]
    hm += list(HINDI_MARK.finditer(head)) + list(HINDI_MARK2.finditer(head))
    if hm:
        head = head[max(x.end() for x in hm):]
    lines = [l.strip() for l in head.splitlines() if l.strip() and not JUNK.search(l)]
    # keep the longest run of English lines that ends at the marks marker
    keep = []
    for l in reversed(lines):
        r, n = english_ratio(l)
        if n < 2 and not keep:
            continue  # stray fragment such as "The" or "|" just above the marks line
        if r >= 0.55 or (n <= 3 and r >= 0.34 and keep):
            keep.insert(0, l)
        else:
            if r >= 0.3 and n >= 6:
                keep.insert(0, l)  # mixed line: trimmed below
            break
    q = re.sub(r'\s+', ' ', ' '.join(keep)).strip()
    q = trim_lead(q)
    q = re.sub(r'^\W*(q\.?\s*\d+\.?|\d+\s*[.)])\s*', '', q, flags=re.I)
    return q.strip(' |;:-—_.,')


def qno_of(text):
    m = re.search(r'(?m)^\W{0,3}Q\s*\.?\s*(\d{1,2})\b', text)
    if m:
        return int(m.group(1))
    m = re.search(r'(?m)^\s*(\d{1,2})\s*[.)]\s+[A-Z“"‘]', text)
    return int(m.group(1)) if m else 0


records = []
for fn in sorted(os.listdir(ocr_dir)):
    if not fn.endswith('.json') or 'essay' in fn:
        continue
    d = json.load(open(os.path.join(ocr_dir, fn)))
    starts = []
    for h in d['heads']:
        m, words, marks, kind = marker(h['text'])
        if not m:
            continue
        q = question_text(h['text'], m, kind)
        if len(q) < 25:
            continue
        starts.append({'page': h['page'], 'text': q, 'words': words, 'marks': marks,
                       'qno': qno_of(h['text'])})
    for i, s in enumerate(starts):
        nxt = starts[i + 1]['page'] if i + 1 < len(starts) else d['pages'] + 1
        cap = 5 if (s['marks'] or 0) >= 20 or s['words'] >= 250 else 3
        end = min(nxt - 1, s['page'] + cap - 1)
        records.append({'pdf': d['pdf'], 'qno': s['qno'] or i + 1, 'seq': i + 1, 'text': s['text'],
                        'words': s['words'], 'marks': s['marks'], 'start': s['page'], 'end': end})

json.dump(records, open(out_path, 'w'), indent=0, ensure_ascii=False)
by = {}
for r in records:
    by[r['pdf']] = by.get(r['pdf'], 0) + 1
for k, v in by.items():
    print(f'{v:3d}  {k}')
print(len(records), 'answers indexed')
