"""IEUM Korean edition with local bilingual search. The original public catalogue stays independent."""
import webbrowser
from acquire import ROOT

class Tunisia:
    paths=('/tn','/ui/tn.js','/ui/tn.css','/ui/destination.js')
    engine=None
    def enable(self,html):
        return html.replace('</head>','<link rel="stylesheet" href="/ui/tn.css"><script defer src="/ui/destination.js"></script></head>').replace(
            '<div class="intro">','''<div class="intro"><div class="destination">
            <span>Find researchers in</span><strong>South Korea</strong>
            <a href="/tn" lang="ko">IEUM · 튀니지 연구자 검색 →</a></div>''')
    def page(self,path):
        if path!='/tn':
            return ('text/css' if path.endswith('.css') else 'text/javascript'),(ROOT/path[1:]).read_bytes()
        template=(ROOT/'ui/tn.html').read_text(encoding='utf8')
        source=(ROOT/'discover.html').read_text(encoding='utf8')
        art=source[source.index('<div class="art">'):source.index('</section>',source.index('<div class="art">'))].strip()
        art=art[:art.rindex('</div>')]
        return 'text/html',template.replace('{{art}}',art).encode()
    def search(self,data):
        q=data.get('query')
        fix=data.get('correction')
        if data.get('method')!='evidence' or not isinstance(q,str) or not 0<len(q.strip())<=240:
            raise ValueError('Invalid query')
        if fix is not None and (not isinstance(fix,str) or len(fix)>400):
            raise ValueError('Invalid English correction')
        if self.engine is None:
            from .search import Search
            self.engine=Search()
        mode,en,hits=self.engine.search(q,fix)
        return dict(destination='TN',route=mode,english=en,hits=hits)


def smoke(app):
    def query(text, correction=None):
        return app.search(dict(method='evidence',query=text,correction=correction))
    for text in ('밀 품종의 유전적 차이', 'genetic variation among wheat varieties'):
        response=query(text)
        hits=response['hits']
        if not hits or 'wheat' not in hits[0]['title'].lower():
            raise RuntimeError('IEUM wheat search failed')
        if any(not h['institutions'] or not h['source'] or not (h['matched'] or h['abstract_terms']) for h in hits):
            raise RuntimeError('Missing evidence')
        print('PASS',response['route'],len(hits),'profiles')
    if query('연구자 찾기')['hits']:
        raise RuntimeError('Topic-free request should return no results')
    edited=query('식수의 수질 평가','quality of drinking water')
    if edited['route']!='manual' or not any(h['abstract_terms'] for h in edited['hits']):
        raise RuntimeError('Correction or abstract check failed')
    print('PASS IEUM 8.6C - bilingual retrieval, evidence and manual corrections')


def start(check=False,open_browser=True):
    from discover_app import server
    with server(public=True,port=0 if check else 48177) as http:
        http.tn=Tunisia()
        if check:
            smoke(http.tn)
            return
        url='http://'+http.address+'/tn'
        print('MARK XLII - SYNAPSE / IEUM',url,'- press Ctrl+C to stop',flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
