"""Reproduce the 15-page report on the public catalogue via run.py --benchmark."""
import csv
import io
import json
from itertools import zip_longest
from pathlib import Path

import numpy as np

from acquire import ROOT
from discover_app import find
from discovery_6b import _positions, qualified, usable
from evaluate_public import matches
from release_index import load_public

REFERENCE = Path(__file__).resolve().parent / 'reference'
OUTPUT = ROOT / 'data' / 'benchmarks'
METHODS = ('keyword', 'bm25', 'terms', 'lsa', 'hybrid', 'abstract',
           'e5', 'fusion', 'semantic', 'balanced')
STANDARD = ('direct', 'abbreviation', 'brief')
METRICS = ('covered', 'first', 'passed', 'returned', 'unique', 'no_overlap')


def probes():
    def read(name):
        return json.loads((ROOT / 'engineering' / name).read_text(encoding='utf8'))

    return {**read('5d_probes.json'), **read('6b_probes.json')}


def save(name, rows):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with (OUTPUT / name).open('w', encoding='utf-8-sig', newline='') as dest:
        writer = csv.DictWriter(dest, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def diagnostics(engine, positions, key, pattern, scores, raw):
    """Score papers separately, before the app's author ranking and display policy."""
    query = key['query']
    sims = engine.neural @ engine.encoder.encode([query])[0]
    top = positions[np.argsort(-sims[positions], kind='stable')[:5]]
    valid = usable(query)
    passed = [matches(pattern, engine.titles[i]) for i in top]
    scores.append(dict(**key, usable=int(valid), best=float(sims[top[0]]),
                       second=float(sims[top[1]]), raw_match=int(any(passed)),
                       retained=len(qualified(sims, positions)) if valid else 0))
    for rank, i in enumerate(top, 1):
        raw.append(dict(**key, rank=rank, work=engine.keys[i], cosine=float(sims[i]),
                        title=engine.titles[i], passes=int(passed[rank - 1])))
    return sims


def evaluate(engine, labels, key, pattern, sims, leads):
    # Use the app's displayed ordering, including its lead-paper diversity policy.
    hits = find(engine, labels, key['query'], key['method'], limit=100)['hits']
    papers = [hit['papers'][0] for hit in hits[:5]]
    passing = []
    for rank, paper in enumerate(papers, 1):
        passed = matches(pattern, paper['title'])
        if passed:
            passing.append(paper)
        leads.append(dict(**key, rank=rank, work=paper['id'], title=paper['title'],
                          doi=paper['doi'], passes=int(passed), shared=' '.join(paper['title_terms']),
                          cosine=float(sims[engine.lookup[paper['id']]])))
    return dict(**key, returned=len(papers), passed=len(passing),
                unique=len({p['id'] for p in passing}), covered=int(bool(passing)),
                no_overlap=int(any(not p['title_terms'] for p in passing)),
                first=int(bool(passing) and passing[0] is papers[0]))


def summarise(rows):
    summary = []
    for cohort in ('standard', 'challenge', 'noise', *STANDARD):
        groups = STANDARD if cohort == 'standard' else (cohort,)
        for method in METHODS:
            subset = [r for r in rows if r['method'] == method and r['group'] in groups]
            totals = {k: sum(r[k] for r in subset) for k in METRICS}
            summary.append(dict(cohort=cohort, method=method, n=len(subset),
                                empty=sum(r['returned'] == 0 for r in subset), **totals))
    return summary


def verify(name):
    """Compare CSV fields, independent of BOM and line endings."""
    def records(folder):
        return csv.reader(io.StringIO((folder / name).read_text(encoding='utf-8-sig')))

    for number, (expected, actual) in enumerate(zip_longest(records(REFERENCE), records(OUTPUT)), 1):
        if expected != actual:
            raise ValueError(f'{name} record {number} differs. Expected {expected}, got {actual}. '
                             'Inspect data/benchmarks before interpreting the results.')


def benchmark():
    engine, labels = load_public()
    positions = _positions(engine)
    rows, leads, scores, raw = [], [], [], []
    for group, questions in probes().items():
        print(f'Running {group} ({len(questions)} requests)...', flush=True)
        for query in questions:
            key = dict(group=group, query=query)
            pattern = questions[query] if isinstance(questions, dict) else None
            sims = diagnostics(engine, positions, key, pattern, scores, raw)
            # Development prompts reproduce the separate diagnostics in the report.
            if group == 'dev_noise':
                continue
            methods = ('keyword', 'semantic', 'balanced') if group == 'development' else METHODS
            for method in methods:
                rows.append(evaluate(engine, labels, dict(**key, method=method), pattern, sims, leads))

    summary = summarise(rows)
    save('summary.csv', summary)
    save('results.csv', rows)
    save('leads.csv', leads)
    save('cosines.csv', scores)
    save('raw_top5.csv', raw)
    counts = {(r['method'], r['cohort']): r for r in summary}
    print('Method       Standard /30   Paraphrases /16   Controls with results /8')
    for method in METHODS:
        standard = counts[method, 'standard']['covered']
        challenge = counts[method, 'challenge']['covered']
        noise = counts[method, 'noise']
        print(f"{method:<13}{standard:>12}{challenge:>18}{noise['n'] - noise['empty']:>26}")

    verify('summary.csv')
    verify('results.csv')
    print(f'PASS: {len(summary)} summary rows and {len(rows)} query-level rows '
          'match the report. Files saved under data/benchmarks/.')
