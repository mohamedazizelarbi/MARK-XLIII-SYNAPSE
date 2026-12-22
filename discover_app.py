"""Loopback-only portfolio demo. Neither queries nor search results are logged."""
from http.server import BaseHTTPRequestHandler,HTTPServer
import json,webbrowser
from discovery import Discovery,METHODS,threadpool_limits,words
from acquire import ROOT
from quality_5d import shortlist,rank,GROUPS,AMBIGUOUS
from reliable_search import create,guarded,postings,OUT,alternative
from explain_match import explain
from discovery_6b import MODES,search

# Browser storage belongs to an origin. Keep the launcher stable, isolate tests.
APP_PORT=48173

def retry_wording(engine,query):
    # Ambiguous short forms require an explicit user choice. Never count a retry as a hit.
    if query.lower() in AMBIGUOUS:
        for group in GROUPS:
            if group[0].lower()==query.lower() and guarded(engine,group[1],'keyword',5):
                return group[1]
    return alternative(engine,query)

ASSETS={'/ui/'+name:mime for mime,files in {
    'text/css':['app.css'], 'text/javascript':['app.js','flight.js'],
    'application/json':['land.json'],
    'image/svg+xml':['globe.svg','synapse.svg'],
    'font/woff2':['inter.woff2','manrope.woff2']
}.items() for name in files}

def reformulated(engine,query,limit=10):
    hits=[]
    pool=shortlist(engine,query)
    positions={r['author']:i for i,r in enumerate(pool,1)}
    for row in rank(pool,'terms',limit):
        papers=[]
        for key,orgs,joint in engine.people[row['author']]:
            doc=engine.docs[key]
            matched=sorted(set(words(row['query']))&set(words(doc['title'])))
            papers.append(dict(id=key,title=doc['title'],date=doc['date'],doi=doc['doi'],
                institutions=orgs,joint=joint,matched=matched,extra=[],support=key==row['lead']))
        papers.sort(key=lambda p:not p['support'])
        trace=dict(rank=positions[row['author']],form_position=row['form_position'],variant=row['variant'])
        hits.append(dict(id=row['author'],score=row['score'],wording=row['query'],papers=papers,ranking=trace))
    return hits

def find(engine,labels,query,method,limit=10):
    if type(limit) is not int or limit not in (10,100):raise ValueError('Invalid result limit')
    if method not in (*METHODS,'terms',*MODES) or not isinstance(query,str) or len(query)>500:raise ValueError('Invalid input')
    query=query.strip()
    if not words(query):return {'hits':[],'unsupported':True}
    if method in MODES:
        hits=search(engine,query,method,limit)
    elif method=='terms':
        hits=reformulated(engine,query,limit)
    else:
        hits=guarded(engine,query,method,limit,explain=True)
    for position,r in enumerate(hits,1):
        name,orcid=labels.get(r['id'],[None,False])
        r.update(name=name or r['id'].split('/')[-1],orcid=orcid)
        if method not in MODES:explain(engine,r,query,method,position)
    return {'hits':hits,'unsupported':not hits,'suggestion':None if hits else retry_wording(engine,query)}

class Handler(BaseHTTPRequestHandler):
    timeout=5
    def log_message(self,*args):pass
    def send(self,status,body,kind='text/plain'):
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; connect-src 'self'; style-src 'self'; script-src 'self'; img-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host')!=self.server.address:return self.send(404,b'')
        if self.server.tn and self.path in self.server.tn.paths:
            kind,body=self.server.tn.page(self.path)
            return self.send(200,body,kind)
        if self.path in ASSETS:
            return self.send(200,(ROOT/self.path[1:]).read_bytes(),ASSETS[self.path])
        if self.path!='/':return self.send(404,b'')
        html=(ROOT/'discover.html').read_text(encoding='utf8')
        if self.server.tn:html=self.server.tn.enable(html)
        html=html.replace('{{count}}',format(len(self.server.labels),',')).replace('{{years}}',self.server.years)
        self.send(200,html.encode(),'text/html')

    def do_POST(self):
        expected=self.server.address
        forbidden=(self.path!='/search' or self.headers.get('Host')!=expected or
            self.headers.get('Origin')!='http://'+expected or self.headers.get_content_type()!='application/json')
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=8192:raise ValueError
            # Unread POST data can reset the connection on Windows before the 403 arrives.
            body=self.rfile.read(n)
            if forbidden:return self.send(403,b'')
            data=json.loads(body)
            if not isinstance(data,dict):raise ValueError
            target=data.get('destination','KR')
            if target=='TN' and self.server.tn:
                result=self.server.tn.search(data)
            elif target=='KR':
                result=find(self.server.engine,self.server.labels,data['query'],data['method'],data.get('limit',10))
            else:raise ValueError
        except (ValueError,TypeError,KeyError):
            if forbidden:return self.send(403,b'')
            return self.send(400,b'Invalid query')
        self.send(200,json.dumps(result).encode(),'application/json')

def server(candidate=False,port=0,public=False):
    expanded=candidate or (OUT/'active.txt').exists()
    if public or (not expanded and (ROOT/'snapshot/manifest.json').is_file()):
        from release_index import load_public
        engine,labels=load_public()
        expanded=True
    elif expanded:
        engine,labels=create(active=not candidate)
    else:
        from public_labels import names
        engine=Discovery()
        engine.postings=postings(engine.titles)
        labels=names()
    http=HTTPServer(('127.0.0.1',port),Handler)
    http.tn=None
    http.engine=engine
    http.labels=labels
    http.years='2021–2023 and 2026' if expanded else '2021–2023'
    http.address='127.0.0.1:'+str(http.server_port)
    return http

def launch(public=False,open_browser=True):
    try:local=server(port=APP_PORT,public=public)
    except OSError as exc:
        if getattr(exc,'winerror',0)==10048 or exc.errno in (48,98):
            raise SystemExit(f'Port {APP_PORT} is busy. Close the previous SYNAPSE launcher and retry.') from None
        raise
    with local as http:
        url='http://'+http.address+'/'
        print('SYNAPSE is running locally at',url,'- close this window to stop.',flush=True)
        if open_browser:webbrowser.open(url)
        try:http.serve_forever()
        except KeyboardInterrupt:pass

if __name__=='__main__':
    with threadpool_limits(limits=1):launch()
