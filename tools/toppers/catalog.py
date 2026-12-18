"""Build reference/topper_copies/catalog.json: who wrote each downloaded copy, and where it came from."""
import json, os, re
from pathlib import Path

R = Path(__file__).resolve().parents[2] / 'reference' / 'topper_copies'
api = json.load(open(f'{R}/sources/next_api.json'))['data']['topperCopies']
url2 = {}
for t in api:
    for c in t['copies']:
        url2[c['url']] = (t, c['text'])

INS = {  # from the InsightsIAS toppers page (cards say Year: 2024)
    'raj-krishna-jha': ('Raj Krishna Jha', 8), 'kanika_goyal': ('Kanika Goyal', 9), 'rangamanju': ('R Rangamanju', 24),
    'kumud-mishra': ('Kumud Mishra', 69), 'tejasvi-deshpande': ('Tejasvi Deshpande', 99), 'apsara': ('Apsara N', 192),
    'madhavi': ('Madhavi R', 446),
}


def nice(name):
    name = re.sub(r'\s+', ' ', name.strip())
    return name.title() if name.isupper() or name.islower() else name


cat = {}
for lst in ('dl_next.tsv', 'dl_alt.tsv', 'dl_ins.tsv'):
    for line in open(f'{R}/sources/{lst}'):
        fn, url = line.rstrip('\n').split('\t')
        if not os.path.exists(f'{R}/pdf/{fn}'):
            continue
        paper = re.search(r'_(gs[1-4]|essay)_', fn).group(1).upper()
        if fn.startswith('next_'):
            t, label = url2[url]
            cat[fn] = {'name': nice(t['name']), 'rank': int(t['rank']), 'cse': int(t['year']), 'paper': paper,
                       'institute': 'NEXT IAS', 'label': f'Mains test series · {label.strip().title().replace("Gs ", "GS ").replace("Iv", "IV").replace("Iii", "III").replace("Ii", "II")}',
                       'pdf_url': url, 'source': 'https://www.nextias.com/toppers-answers-ias'}
        elif fn.startswith('ins_'):
            key = next(k for k in INS if k in fn)
            name, rank = INS[key]
            cat[fn] = {'name': name, 'rank': rank, 'cse': 2024, 'paper': paper, 'institute': 'InsightsIAS',
                       'label': 'Mains test series', 'pdf_url': url,
                       'source': 'https://www.insightsonindia.com/upsc-toppers-answer-copies-download-ias-topper-mains-copies-by-insightsias/'}
        else:
            cat[fn] = {'name': 'Shakti Dubey', 'rank': 1, 'cse': 2024, 'paper': paper, 'institute': 'ForumIAS',
                       'label': 'Mains Guidance Programme sample copy', 'pdf_url': url,
                       'source': 'https://forumias.com/blog/shakti-dubey-upsc-ias-2024-topper-air-1-biography-state-marksheet-and-answer-copy/'}
json.dump(cat, open(f'{R}/catalog.json', 'w'), indent=1, ensure_ascii=False)
print(len(cat), 'copies catalogued')
for k in list(cat)[:3] + list(cat)[-3:]:
    print(k, cat[k]['name'], cat[k]['rank'], cat[k]['cse'], cat[k]['label'])
