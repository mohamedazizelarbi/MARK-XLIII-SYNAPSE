"""Replay authored engineering probes against the exact catalogue shipped in Git."""
import json
import re
from acquire import ROOT
from discover_app import server, find, threadpool_limits


def matches(pattern, title):
    """Apply the report's title rule only after retrieval."""
    return bool(pattern and re.search(pattern, re.sub(r'[^\w]+', ' ', title), re.I))


def replay():
    prompts = json.loads((ROOT / 'engineering/6b_probes.json').read_text(encoding='utf8'))
    with threadpool_limits(limits=1), server(public=True) as http:
        def leads(q, method):
            hits = find(http.engine, http.labels, q, method, limit=100)['hits']
            return [hit['papers'][0] for hit in hits[:5]]

        print('Method,queries_covered,queries_without_word_overlap,passing_slots,returned_slots,noise_with_results')
        for method in ['keyword', 'terms', 'e5', 'semantic', 'balanced']:
            covered = novel = matched = slots = 0
            for query, pattern in prompts['challenge'].items():
                papers = leads(query, method)
                good = [p for p in papers if matches(pattern, p['title'])]
                covered += bool(good)
                novel += any(not p['title_terms'] for p in good)
                matched += len(good)
                slots += len(papers)
            noise = sum(bool(leads(q, method)) for q in prompts['noise'])
            print(method, covered, novel, matched, slots, noise, sep=',')


if __name__ == '__main__':
    replay()
