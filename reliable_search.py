"""Conservative local display policy for the portfolio. Unfiltered methods remain available to evaluation."""
import json,hashlib,math
from collections import defaultdict,Counter
from discovery import Discovery,order,words,fusion
from acquire import ROOT
from e5_files import REV
import numpy as np

OUT=ROOT/'data/phase5c'

STOP=set('a an the to and or of for on from with in about at by into using is are as how what can i my we am need want seeking find researcher researchers research partner partners collaborate collaboration looking work who expert experts expertise study studies project help me please someone korean korea south tunisia tunisian'.split())

def canonical(w):
    if len(w)>4 and w.endswith('ies'):return w[:-3]+'y'
    if len(w)>3 and w.endswith('s') and not w.endswith(('ss','us','is')):return w[:-1]
    return w

def concepts(q):
    return {canonical(w) for w in words(q) if w not in STOP}

def postings(titles):
    ix=defaultdict(list)
    for i,t in enumerate(titles):
        for w in concepts(t):ix[w].append(i)
    return ix

def eligible_titles(index,q,n):
    required=concepts(q)
    counts=Counter(i for w in required for i in index.get(w,()))
    # Require every term on short topics. Longer descriptions require two thirds on a single paper.
    minimum=len(required) if len(required)<=3 else math.ceil(2*len(required)/3)
    support=np.zeros(n,dtype=bool)
    for i,c in counts.items():
        if c>=minimum:support[i]=True
    return support

def ordered_terms(text):
    return [canonical(w) for w in words(text) if w not in STOP]

def tighten(titles,q,mask):
    """Post-audit policy. Require corroboration for single words, prefer adjacent phrases."""
    phrase=ordered_terms(q)
    if len(phrase)==1 and mask.sum()<2:return np.zeros_like(mask)
    if len(phrase) not in (2,3):return mask
    direct=np.zeros_like(mask)
    for i in np.flatnonzero(mask):
        ts=ordered_terms(titles[i])
        direct[i]=any(ts[j:j+len(phrase)]==phrase for j in range(len(ts)-len(phrase)+1))
    return direct if direct.any() else mask

def alternative(engine,q):
    tokens=words(q)
    if len(tokens)==1 and len(q)>6 and q.lower().endswith('ing'):
        root=q.lower()[:-3]
        for term in [root,root+'e']:
            if len(engine.postings.get(term,()))>=2:return term

def guarded(engine,q,method,limit=10,scores=None,strict=True,explain=False):
    mask=eligible_titles(engine.postings,q,len(engine.keys))
    if strict:mask=tighten(engine.titles,q,mask)
    if not mask.any():return []
    if scores is None:scores=engine.score(q)
    # Score only supporting titles. Profile methods keep their original author score.
    adjusted={}
    for m in (('bm25','e5') if method=='fusion' else (method,)):
        authors,papers=scores[m]
        per_title=np.where(mask,papers,0.)
        best=engine.best(per_title)
        adjusted[m]=(np.where(best>0,authors,0.) if m in ('keyword','lsa','hybrid') else best,per_title)
    if method=='fusion':
        lists=[order(adjusted[m][0]) for m in ('bm25','e5')]
        adjusted[method]=(fusion(lists,len(engine.ids)),None)
    # Show different lead papers first so a single shared paper cannot fill the shortlist.
    ranked=engine.results(q,method,100,adjusted)
    seen=set()
    distinct=[];others=[]
    for hit in ranked:
        lead=hit['papers'][0]['id']
        (others if lead in seen else distinct).append(hit)
        seen.add(lead)
        if len(distinct)==limit:break
    hits=(distinct+others)[:limit]
    if strict and len(concepts(q))==1 and len(seen)<2:return []
    if explain:
        positions={h['id']:i for i,h in enumerate(ranked,1)}
        for hit in hits:
            i=engine.authors[hit['id']]
            trace={'rank':positions[hit['id']]}
            if method=='fusion':
                for name,indices in zip(('bm25','e5'),lists):
                    trace[name]=indices.index(i)+1 if i in indices[:100] else None
                    if adjusted[name][0][i]>0:
                        keys=[k for k,*_ in engine.people[hit['id']]]
                        trace[name+'_paper']=max(keys,key=lambda k:adjusted[name][1][engine.lookup[k]])
            if method=='hybrid':
                trace.update({name:float(scores[name][0][i]) for name in ('keyword','lsa')})
            hit['ranking']=trace
    return hits

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as file:
        for b in iter(lambda:file.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def assets(folder):
    return {name:sha(folder/name) for name in ['manifest.json','verified.json',REV+'/titles.npy',
                'lsa128/basis.npy','lsa128/idf.json','lsa128/tfidf.npz']}

def create(active=False):
    from recent_index import load
    folder,d=load(active)
    if active:
        if assets(folder)!=json.loads((folder/'release.json').read_text())['assets']:
            raise ValueError('Index checksums changed. Reverify before use.')
    proof=json.loads((folder/'verified.json').read_text())
    labels=proof['labels']
    if proof['source']!=sha(folder/'manifest.json') or not labels or not labels.keys()<=d['profiles'].keys():
        raise ValueError('Source mismatch')
    engine=Discovery(lambda:(folder,d['documents'],d['profiles']),labels)
    engine.postings=postings(engine.titles)
    if set(engine.ids)!=set(labels):raise ValueError('Author mismatch')
    return engine,labels
