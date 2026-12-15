"""5D experimental retrieval. No evaluation expressions, labels or formal briefs are loaded here."""
from collections import defaultdict
import json,re
from acquire import ROOT
from reliable_search import guarded,concepts,ordered_terms,canonical
from discovery import words

GROUPS=json.loads((ROOT/'engineering/5d_terms.json').read_text(encoding='utf8'))
FILLER={'collaborator','collaborators','working','works','studying','specialising','specializing'}
SPELLING={'tumour':'tumor','tumours':'tumors','modelling':'modeling','optimisation':'optimization',
          'behaviour':'behavior','apnoea':'apnea','fibre':'fiber','fibres':'fibers','anaemia':'anemia'}
# Do not broaden a query into short or ambiguous acronyms as a substitute for the long form.
AMBIGUOUS={'pet','ct','cvd','pv','ev','lib','led','bms','gis','fem','asr','nlp'}

def terms(q):
    return [w for w in words(q) if w not in FILLER and concepts(w)]

def variants(q):
    tokens=terms(q)
    if not tokens:return []
    out=[' '.join(tokens)]
    american=[SPELLING.get(w,w) for w in tokens]
    out.append(' '.join(american))
    normal=[canonical(w) for w in tokens]
    # Longest matching substring with no other edits to the context.
    options=[]
    for group in GROUPS:
        for label in group:
            pattern=[canonical(w) for w in terms(label)]
            if not pattern:continue
            for i in range(len(tokens)-len(pattern)+1):
                if normal[i:i+len(pattern)]==pattern:
                    if len(pattern)==1 and pattern[0] in AMBIGUOUS:continue
                    options.append((len(pattern),i,group))
    if options:
        size,start,group=max(options,key=lambda x:x[0])
        for term in group:
            replacement=terms(term)
            if len(replacement)==1 and replacement[0] in AMBIGUOUS:continue
            out.append(' '.join(tokens[:start]+replacement+tokens[start+size:]))
    # Singular forms handle sparse vocabularies with no plural postings.
    if normal!=tokens:out.append(' '.join(normal))
    return list(dict.fromkeys(v for v in out if v))[:6]

def baseline(engine,q,n=5):
    return [dict(author=h['id'],lead=h['papers'][0]['id'],query=q)
            for h in guarded(engine,q,'keyword',n)]

def shortlist(engine,q,cap=30):
    found={}
    forms=variants(q)
    for number,form in enumerate(forms):
        needed=concepts(form)
        if not needed or any(w not in engine.postings for w in needed):continue
        hits=guarded(engine,form,'keyword',cap)
        for pos,hit in enumerate(hits):
            lead=hit['papers'][0]
            if not needed<=concepts(lead['title']):continue
            a=hit['id']
            score=1/(20+pos+min(number,1)*2)
            item=found.setdefault(a,dict(author=a,score=0.,evidence={}))
            if score>item['score']:
                item.update(score=score,lead=lead['id'],query=form,form_position=pos+1,variant=number>0)
            item['evidence'][lead['id']]=form
            # A bonus needs a separate title with the ordered topic phrase.
            phrase=ordered_terms(form)
            for p in hit['papers'][1:]:
                ts=ordered_terms(p['title'])
                if any(ts[i:i+len(phrase)]==phrase for i in range(len(ts)-len(phrase)+1)):
                    item['evidence'].setdefault(p['id'],form)
    return sorted(found.values(),key=lambda x:(-x['score'],x['author']))[:cap]

def diversify(ranked,n):
    distinct=[];duplicates=[];seen=set()
    for row in ranked:
        (duplicates if row['lead'] in seen else distinct).append(row)
        seen.add(row['lead'])
    return (distinct+duplicates)[:n]

def rank(items,mode,n=5,model=None,engine=None,q='',max_titles=40):
    if mode not in ('terms','depth','cross'):raise ValueError(mode)
    if not items:return []
    raw={}
    if mode=='cross':
        keys=list(dict.fromkeys([x['lead'] for x in items]+[k for x in items for k in x['evidence']]))[:max_titles]
        raw=dict(zip(keys,model.logits(q,[engine.docs[k]['title'] for k in keys])))
    rows=[]
    for x in items:
        row=x.copy()
        if mode=='cross':
            k=max((k for k in x['evidence'] if k in raw),key=lambda k:raw[k])
            row.update(lead=k,query=x['evidence'][k],score=raw[k])
        if mode!='terms' and len(x['evidence'])>1:
            if mode=='depth':row['score']*=1.1
            else:row['score']+=0.1
        rows.append(row)
    return diversify(sorted(rows,key=lambda r:(-r['score'],r['author'])),n)
