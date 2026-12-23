"""Replay IEUM locally. Compare real output IDs and recompute the original title rules."""
import csv
import json
from pathlib import Path
import re
import unicodedata
from threadpoolctl import threadpool_limits
from ieum import assets
from ieum.app import Tunisia
from e5_files import setup

HERE = Path(__file__).parent


def normalise(title):
    text = unicodedata.normalize('NFKC', title).casefold()
    text = ''.join(unicodedata.normalize('NFD', x)[0] if 'LATIN' in unicodedata.name(x, '') else x for x in text)
    return re.sub(r'[\W_]+', ' ', text).strip()


def check():
    setup(download=False)
    assets.setup(download=False)
    app = Tunisia()
    tests = json.loads((HERE / 'topics.json').read_bytes())
    with (HERE / 'reference.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 70:
        raise ValueError('Incomplete reference file')
    count = 0
    for i, r in enumerate(rows):
        group, lang = ('topics', 'ko') if i < 30 else ('topics', 'en') if i < 60 else ('controls', 'ko')
        topic = tests[group][i % 30]
        if (group, lang, topic[lang]) != (r['group'], r['language'], r['query']):
            raise ValueError(f'Unexpected question at row {i + 1}')
        output = app.search(dict(method='evidence', query=r['query']))
        hits = output['hits']
        for field, column in [('author', 'author_ids'), ('work', 'result_ids')]:
            if [h[field].rsplit('/', 1)[-1] for h in hits] != r[column].split():
                raise ValueError(f'Changed {field} ranking at row {i+1}')
        if output['english'] != r['translation'] or output['route'] != r['route']:
            raise ValueError(f'Interpretation changed at row {i+1}')
        if group == 'topics':
            patterns = [re.compile(r'\b(?:' + p + r')\b') for p in topic['required']]
            flags = ''.join(str(int(all(p.search(normalise(h['title'])) for p in patterns))) for h in hits)
            if (flags or '-') != r['title_hits']:
                raise ValueError(f'Title evidence changed at row {i+1}')
        count += len(hits)
        if (i+1) % 10 == 0:
            print(f'{i+1}/70 requests matched', flush=True)
    print(f'PASS {count} ranked leads. Abstract judgements are archived, not recomputed.')
    for language in ('ko', 'en'):
        topics = [r for r in rows if r['language'] == language and r['group'] == 'topics']
        print(language, 'title hits', sum('1' in r['title_hits'] for r in topics),
              'archived same-paper hits', sum('1' in r['paper_hits'] for r in topics))


if __name__ == '__main__':
    with threadpool_limits(1):
        check()
