"""Local public runtime. No API calls or development corpus needed."""
import gzip
import json
import tempfile
from pathlib import Path
import numpy as np
import sklearn
from acquire import ROOT
from discovery import Discovery, prepare
from e5_files import REV
from reliable_search import postings, sha

SNAPSHOT = ROOT / 'snapshot'
CACHE_FILES = ('basis.npy', 'idf.json', 'tfidf.npz')


def check_snapshot(folder=SNAPSHOT):
    info = json.loads((folder / 'manifest.json').read_text(encoding='utf8'))
    if info['schema'] != 1 or info['e5'] != REV:
        raise ValueError('Snapshot schema or E5 revision mismatch.')
    for name in ('catalogue.json.gz', 'titles.npy'):
        if sha(folder / name) != info['sha256'][name]:
            raise ValueError(f'Checksum mismatch in snapshot/{name}. Restore the file from Git.')
    with gzip.open(folder / 'catalogue.json.gz', 'rt', encoding='utf8') as source:
        data = json.load(source)
    docs, people, labels = data['documents'], data['profiles'], data['labels']
    keys = {k for rows in people.values() for k, _, _ in rows}
    if (set(people) != set(labels) or keys != docs.keys() or
            len(people) != info['profiles'] or len(docs) != info['papers'] or
            len(data['terms']) != info['term_lists'] or not data['terms'].keys() <= docs.keys()):
        raise ValueError('Broken author, publication or feature links.')
    return info, data


def cache_hashes(path):
    return {name: sha(path / 'lsa128' / name) for name in CACHE_FILES}


def valid_cache(path):
    try:
        return cache_hashes(path) == json.loads((path / 'complete.json').read_text())
    except (OSError, ValueError):
        return False


def prepare_cache(folder, data):
    if valid_cache(folder):
        return
    print('Building TF-IDF and LSA from the screened titles...', flush=True)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        temp = Path(work)
        prepare(lambda: (temp, data['documents'], data['profiles']))
        (temp / 'complete.json').write_text(json.dumps(cache_hashes(temp)))
        (folder / 'lsa128').mkdir(exist_ok=True)
        for name in CACHE_FILES:
            (temp / 'lsa128' / name).replace(folder / 'lsa128' / name)
        (temp / 'complete.json').replace(folder / 'complete.json')


def load_public():
    info, data = check_snapshot()
    key = info['sha256']['catalogue.json.gz'][:16] + '-' + sklearn.__version__
    folder = ROOT / 'data' / 'public' / key
    prepare_cache(folder, data)
    features = {k: {'terms': v} for k, v in data['terms'].items()}
    engine = Discovery(lambda: (folder, data['documents'], data['profiles']),
                       data['labels'], features, SNAPSHOT / 'titles.npy')
    if len(engine.ids) != info['profiles'] or not np.allclose(np.linalg.norm(engine.neural, axis=1), 1, atol=1e-5):
        raise ValueError('Unexpected number of profiles or invalid title vectors.')
    engine.postings = postings(engine.titles)
    return engine, data['labels']
