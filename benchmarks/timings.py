"""Repeat the technical report's warm in-process timing study (Table 8)."""
from time import perf_counter

import numpy as np

from benchmarks.replay import STANDARD, probes, save
from discover_app import find
from release_index import load_public


def measure():
    engine, labels = load_public()
    groups = probes()
    queries = [q for group in (*STANDARD, 'challenge') for q in groups[group]]
    methods = ('keyword', 'terms', 'semantic', 'balanced')
    for method in methods:
        find(engine, labels, 'solar panel cleaning', method, limit=100)

    rows = []
    for trial in range(3):
        print(f'Timing pass {trial + 1}/3...', flush=True)
        for i, query in enumerate(queries):
            start = perf_counter()
            vector = engine.encoder.encode([query])[0]
            encoder_ms = 1000 * (perf_counter() - start)
            start = perf_counter()
            _ = engine.neural @ vector
            dot_ms = 1000 * (perf_counter() - start)
            row = dict(trial=trial + 1, query=query, encoder_ms=encoder_ms, dot_ms=dot_ms)
            offset = (i + trial) % len(methods)
            for method in methods[offset:] + methods[:offset]:
                start = perf_counter()
                find(engine, labels, query, method, limit=100)['hits']
                row[method] = 1000 * (perf_counter() - start)
            rows.append(row)

    save('timings.csv', rows)
    print('Operation       Median ms    p95 ms')
    for name in ('encoder_ms', 'dot_ms', *methods):
        median, p95 = np.percentile([r[name] for r in rows], [50, 95])
        print(f'{name:<15}{median:>10.2f}{p95:>10.2f}')
    print(f'{len(rows)} observations per operation in data/benchmarks/timings.csv')
