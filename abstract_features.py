"""Phase 5B.4. Save only repeated terms from OA-labelled CC BY / CC0 works."""
import re,json,hashlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from acquire import fetch
from encode_titles import read,used
from datetime import datetime,timezone

def reduce_abstract(w):
    loc=w.get('primary_location') or {}
    licence=loc.get('license')
    idx=w.get('abstract_inverted_index') or {}
    terms=Counter()
    if loc.get('is_oa') and licence in ('cc-by','cc0'):
        for token,positions in idx.items():
            t=token.strip('.,():;').lower()
            if re.fullmatch('[a-z]{4,35}',t):terms[t]+=len(positions)
    return dict(licence=licence,available=bool(idx),terms={t:v for t,v in sorted(terms.items()) if v>=2})

def collect(download=False):
    folder,docs,p=read()
    keys=used(p)
    dest=folder/'features'
    dest.mkdir(exist_ok=True)
    def page(start):
        part=keys[start:start+50]
        path=dest/f'{start}.json'
        if not path.exists() and download:
            query=dict(filter='publication_year:2021-2023,openalex_id:'+'|'.join(k.split('/')[-1] for k in part),
                       select='id,primary_location,abstract_inverted_index',per_page=100)
            d=fetch(query)
            items={w['id']:reduce_abstract(w) for w in d['results']}
            if set(items)!=set(part):raise ValueError('Missing work in abstract batch')
            tmp=path.with_suffix('.tmp')
            tmp.write_text(json.dumps(dict(items=items,cost=d['meta']['cost_usd'],at=datetime.now(timezone.utc).isoformat())))
            tmp.replace(path)
        data=json.loads(path.read_text())
        if set(data['items'])!=set(part):raise ValueError('Feature page changed')
        return data
    with ThreadPoolExecutor(2) as pool:
        parts=list(pool.map(page,range(0,len(keys),50)))
    abstracts={k:v for p in parts for k,v in p['items'].items()}
    return abstracts,round(sum(p['cost'] for p in parts),5)
if __name__=='__main__':
    data,quota=collect(True)
    print(len(data),sum(v['available'] for v in data.values()),sum(bool(v['terms']) for v in data.values()),quota)
