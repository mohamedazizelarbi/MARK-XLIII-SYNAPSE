"""Semantic and balanced retrieval over the existing checked author pool.

The neural path has no lexical eligibility rule. Ranking uses cosine on
unit-normalised English E5 vectors. Scores are not relevance probabilities.
"""
from collections import defaultdict
import re
import numpy as np
from discovery import words
from reliable_search import concepts,guarded
from quality_5d import shortlist,rank
from explain_match import title_evidence

MODES=('semantic','balanced')
MINIMUM=.85
SECOND=.84
WINDOW=.015
WEIGHTS={'E5':1.0,'BM25':.55,'Expanded terms':.55}
MAX_RESULTS=20

def usable(query):
    # A malformed extra word can otherwise be drowned out by a valid topic.
    # Leave standalone abbreviations such as AAA and IEEE intact.
    malformed=re.search(r'\b([a-z])\1{2,}[a-z]{3,}\b',query) or re.search(r'([a-zA-Z])\1{3}',query.lower())
    return bool(concepts(query) and re.search('[a-zA-Z]',query) and not malformed)

def _positions(engine):
    if not hasattr(engine,'semantic_positions'):
        # E5-small-v2 is English. Omit Korean-script titles and titles from excluded IDs.
        engine.semantic_positions=np.array([i for i in np.unique(engine.positions)
            if re.search('[A-Za-z]',engine.titles[i]) and not re.search('[가-힣]',engine.titles[i])],dtype=int)
    return engine.semantic_positions

def qualified(similarities,index,minimum=MINIMUM,second=SECOND):
    # Two distinct papers must clear the respective thresholds. A coauthor is not another paper.
    if len(index)<2:return np.empty(0,dtype=int)
    ranked=index[np.argsort(-similarities[index],kind='stable')]
    best=float(similarities[ranked[0]])
    if best<minimum or float(similarities[ranked[1]])<second:return ranked[:0]
    return ranked[similarities[ranked]>=max(minimum,best-WINDOW)]

def neural_rows(engine,sims):
    pos=qualified(sims,_positions(engine))
    if not len(pos):return []
    passed=np.zeros_like(sims)
    passed[pos]=sims[pos]
    authors=engine.best(passed)
    rows=[]
    for i in np.argsort(-authors,kind='stable'):
        if authors[i]<=0:break
        aid=engine.ids[i]
        lead=max((k for k,_,_ in engine.people[aid]),key=lambda k:passed[engine.lookup[k]])
        rows.append((aid,lead,float(authors[i]),None))
    return rows

def lexical_rows(engine,q,scores):
    direct=guarded(engine,q,'bm25',100,scores)
    expanded=rank(shortlist(engine,q),'terms',30)
    return {
        'BM25':[(r['id'],r['papers'][0]['id'],r['score'],None) for r in direct],
        'Expanded terms':[(r['author'],r['lead'],r['score'],r['query']) for r in expanded]
    }

def merge(lists,method):
    pool={}
    for signal,rows in lists.items():
        for i,(a,k,score,wording) in enumerate(rows,1):
            row=pool.setdefault(a,dict(id=a,score=0.,ranking={},papers=defaultdict(float)))
            contribution=score if method=='semantic' else WEIGHTS[signal]/(60+i)
            row['score']+=contribution
            row['papers'][k]+=contribution
            row['ranking'][signal]=dict(rank=i,paper=k,score=score,contribution=contribution,wording=wording)
    primary=[];shared=[];seen=set()
    for i,row in enumerate(sorted(pool.values(),key=lambda x:(-x['score'],x['id'])),1):
        row['before_diversity']=i
        lead=max(row['papers'],key=row['papers'].get)
        row['lead']=lead
        (shared if lead in seen else primary).append(row)
        seen.add(lead)
    return primary+shared

def describe(engine,row,q,mode,position):
    signals=row['ranking']
    record={k:dict(id=k,title=engine.docs[k]['title'],date=engine.docs[k]['date'],doi=engine.docs[k]['doi'],
                institutions=org,joint=joint,matched=sorted(set(words(q))&set(words(engine.docs[k]['title']))),
                extra=[],support=k in row['papers']) for k,org,joint in engine.people[row['id']]}
    for name,r in signals.items():
        paper=record[r['paper']]
        paper.setdefault('selected_by',[]).append(name)
        if name=='E5':paper['similarity']=r['score']
        if r['wording'] and r['wording']!=q.lower():paper['expanded_as']=r['wording']
    ordered=sorted(record.values(),key=lambda p:-row['papers'].get(p['id'],0))
    # Stable choice of lead even when contributions tie.
    ordered.remove(record[row['lead']])
    ordered.insert(0,record[row['lead']])
    hit=dict(id=row['id'],score=row['score'],ranking=signals,papers=ordered)
    info=title_evidence(hit,q)
    for p in ordered:
        if p['support'] and ('similarity' in p or p.get('expanded_as')):
            p['unshared']=p.pop('missing',[])
    neural=signals.get('E5')
    if neural:
        match=record[neural['paper']]
        shared=match['title_terms']
        hit['e5_cosine']=neural['score']
        info['kind']='Semantic E5' if len(signals)==1 else 'E5 + text evidence'
        overlap=('Shared title words include '+', '.join(shared)+'.' if shared else
                 'The E5 title shares no topic words with the query.')
        summary='E5 found a related publication by comparing meaning. '+overlap+' Check the paper for relevance.'
    else:
        info['kind']='Text evidence'
        summary='Only text search supported this profile. Its papers did not qualify for the E5 list.'
    if 'Expanded terms' in signals:
        variant=signals['Expanded terms']['wording']
        if variant!=q.lower():summary+=f' Expanded terms used “{variant}”.'
    if mode=='semantic':
        why='English E5 compares your request with publication titles as 384-dimensional vectors. The highest qualifying cosine sets the author score. No shared keyword is required.'
    else:
        why='Balanced search adds weight / (60 + position) for each ranked list. '+ ' '.join(
            f'{s} ranked this profile {r["rank"]} (weight {WEIGHTS[s]:g}).' for s,r in signals.items())
    if neural:why+=f' E5 cosine {neural["score"]:.4f} measures similarity, not confidence or suitability.'
    if position!=row['before_diversity']:
        why+=f' Moved from {row["before_diversity"]} to {position} to show distinct lead papers first.'
    info.update(why=why,summary=summary,position=position)
    hit['explanation']=info
    return hit

def search(engine,q,method,limit=10):
    if method not in MODES:raise ValueError('Unknown mode')
    if not usable(q):return []
    if method=='semantic':
        query=engine.encoder.encode([' '.join(q.split())])[0]
        lists={'E5':neural_rows(engine,engine.neural@query)}
    else:
        scores=engine.score(q)
        lists={'E5':neural_rows(engine,scores['e5'][1]),**lexical_rows(engine,q,scores)}
    pool=merge(lists,method)
    return [describe(engine,row,q,method,i) for i,row in enumerate(pool[:min(limit,MAX_RESULTS)],1)]
