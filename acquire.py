"""OpenAlex acquisition for the bounded SYNAPSE portfolio corpus."""
import gzip, hashlib, json, subprocess, time
from pathlib import Path
from urllib.parse import urlencode
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'data/oa_portfolio'
CFG = json.loads((ROOT/'configs/discovery.json').read_text())
SELECT = 'id,doi,title,publication_date,publication_year,type,is_retracted,is_authors_truncated,authorships'
FIELD = 'authorships.institutions.country_code:'

def partitions():
    for y in CFG['profile_years']:
        assert 2021 <= y <= 2023
        base = f'publication_year:{y},authors_count:<21,type:article|conference-paper,'
        for c in ['TN','KR']:
            yield f'{y}-{c}', dict(filter=base+FIELD+c+',countries_distinct_count:1',sample=1000,seed=42)
        yield f'{y}-joint', dict(filter=base+FIELD+'TN,'+FIELD+'KR')

def fetch(params):
    url = 'https://api.openalex.org/works?' + urlencode(params)
    for attempt in range(4):
        r = subprocess.run(['curl.exe','--compressed','-sS','--max-time','60','-w','\n%{http_code}',url],capture_output=True)
        payload,_,status = r.stdout.rpartition(b'\n')
        if status in [b'429',b'401',b'403']:
            raise RuntimeError('Quota or access limit. Resume later.')
        if not r.returncode and status == b'200':
            return json.loads(payload)
        if not r.returncode and not status.startswith(b'5'):
            raise RuntimeError(str(status)+str(payload[:180]))
        time.sleep(2**attempt)
    raise RuntimeError('Network unavailable after bounded retries')

def pages(name,spec,online=False,folder=CACHE):
    folder.mkdir(exist_ok=True,parents=True)
    cursor='*'
    count=0
    expected=None
    seen=set()
    for page in range(1,101):
        params=dict(spec,select=SELECT,per_page=100)
        if 'sample' in spec:params['page']=page
        else:params['cursor']=cursor
        path=folder/f'{name}-{page:03}.json.gz'
        fresh=not path.exists()
        if fresh:
            if not online:raise FileNotFoundError(path)
            d=fetch(params)
            rows=d['results']
            for w in rows:
                for s in w['authorships']:
                    reduced=dict(id=s['author']['id'],countries=s['countries'],
                                 institutions=[[i['id'],i['country_code'],i['display_name']] for i in s['institutions']])
                    s.clear()
                    s.update(reduced)
            obj=dict(query=params,rows=rows,total=d['meta']['count'],next=d['meta'].get('next_cursor'),
                     cost=d['meta'].get('cost_usd'),retrieved=datetime.now(timezone.utc).isoformat())
            raw=gzip.compress(json.dumps(obj,ensure_ascii=False).encode())
        else:
            raw=path.read_bytes()
            obj=json.loads(gzip.decompress(raw))
        if obj['query']!=params:raise ValueError('Query mismatch')
        if expected is None:expected=obj['total']
        if expected!=obj['total']:raise ValueError('Source total changed')
        for w in obj['rows']:
            if w['publication_year']!=int(name[:4]) or w['id'] in seen:raise ValueError('Duplicate or wrong year '+name)
            seen.add(w['id'])
        count+=len(obj['rows'])
        if count>expected or (not obj['rows'] and count<expected):raise ValueError('Count mismatch')
        if fresh:
            tmp=path.with_suffix('.tmp')
            tmp.write_bytes(raw)
            tmp.replace(path)
        yield path,hashlib.sha256(raw).hexdigest(),obj
        if count==expected:return
        cursor=obj['next']
        if not cursor and 'sample' not in spec:raise ValueError('Missing cursor')
    raise RuntimeError('Page limit')

def acquire(part):
    name,spec=part
    print(name,sum(len(d['rows']) for _,_,d in pages(name,spec,True)),flush=True)

if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as pool:list(pool.map(acquire,partitions()))
