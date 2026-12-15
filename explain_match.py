"""Faithful explanations from local search evidence. No generated author biographies."""
from discovery import words
from reliable_search import concepts,canonical,STOP
from keyword_index import vector

def _phrase(text,query):
    """Consecutive tokens, with only simple plural normalisation."""
    phrase=[canonical(w) for w in words(query) if w not in STOP]
    title=[canonical(w) for w in words(text)]
    return bool(phrase) and any(title[i:i+len(phrase)]==phrase for i in range(len(title)-len(phrase)+1))

def title_evidence(hit,query):
    wording=hit.get('wording',query)
    needed=concepts(wording)
    lines=[]
    for p in hit['papers']:
        common=needed & concepts(p['title'])
        p['title_terms']=list(dict.fromkeys(w for w in words(p['title']) if canonical(w) in common))
        p['all_terms']=bool(needed) and common==needed
        p['phrase']=p['all_terms'] and _phrase(p['title'],wording)
        if p['support']:
            # Keep the query spelling for people reading the warning.
            p['missing']=list(dict.fromkeys(w for w in words(wording) if canonical(w) in needed-common))
    lead=hit['papers'][0]
    if lead['missing']:
        kind='Partial title match'
        lines.append('The lead title contains only some of the search terms. Check the missing terms below.')
    elif len(needed)==1:
        kind='Title word match'
    elif lead['phrase']:
        kind='Phrase in title'
    else:
        kind='Words in title'
        lines.append('The words appear separately. Read the title to check whether they describe the same idea.')
    matching=[p for p in hit['papers'] if p['all_terms']]
    n=len(matching)
    count=len(hit['papers'])
    if n:
        latest=max(p['date'] for p in matching)[:4]
        lines.append(f'{n} of {count} indexed titles contain'+('s' if n==1 else '')+
                     (' the search term' if len(needed)==1 else ' all search terms')+
                     f'. The latest such paper is from {latest}.')
    else:
        lines.append(f'None of the {count} indexed titles contains all the search terms together.')
    if hit.get('wording') and wording.casefold()!=query.casefold():
        lines.insert(0,f'Expanded terms matched “{wording}” for “{query}”. Check that this wording fits your project.')
    return dict(kind=kind,summary=' '.join(lines),matching_titles=n,wording=wording)

def explain(engine,hit,query,method,position):
    info=title_evidence(hit,query)
    trace=hit['ranking']
    score=hit['score']
    if method=='keyword':
        i=engine.authors[hit['id']]
        weights=vector(query,engine.idf)
        parts=[(term,float(engine.profiles[i,engine.cols[term]])*value) for term,value in weights.items()]
        parts=sorted(((t,v) for t,v in parts if v>0),key=lambda x:(-x[1],x[0]))
        info['contributions']=parts
        top=', '.join('“'+t+'”' for t,v in parts[:3])
        why='TF-IDF compares your query with all indexed titles for this author. Rarer shared words and word pairs carry more weight.'
        if top:why+=' The largest contributions came from '+top+'.'
    elif method=='terms':
        why=f'The best search wording placed this author at position {trace["form_position"]} in its keyword results. '
        why+=('An alternative wording receives a two-place penalty when the lists are combined.'
              if trace['variant'] else 'The first wording receives no ranking penalty.')
    elif method=='fusion':
        components=[]
        for m,label in [('bm25','BM25'),('e5','E5')]:
            r=trace[m]
            components.append(f'{label} ranked this author {r}' if r else f'{label} gave no top-100 contribution')
            for p in hit['papers']:
                if p['id']==trace.get(m+'_paper'):
                    p.setdefault('selected_by',[]).append(label)
        why='. '.join(components)+'. Each list contributes 1 / (60 + rank) for its first 100 researchers.'
    elif method=='hybrid':
        a,b=trace['keyword'],trace['lsa']
        why=(f'The score averages keyword similarity ({a:.4f}) and similarity from patterns across titles ({b:.4f}).'
             if abs(score-(a+b)/2)<1e-8 else 'The query had no usable latent representation. Its keyword score was used.')
    elif method=='lsa':
        why='LSA compares patterns of words that occur together across publication titles. The profile score uses all indexed titles for this author.'
    elif method=='e5':
        why='E5 compares the meaning of your query with each eligible title. The most similar title sets the score. Highlighted words show overlap only.'
    elif method=='abstract':
        why='BM25 uses the strongest eligible paper. It counts title words and, when available, repeated terms from an eligible open abstract.'
    elif method=='bm25':
        why='BM25 scores each eligible title by word rarity, frequency and title length. The highest scoring title sets the author score.'
    else:raise ValueError(method)
    if trace['rank']!=position:
        why+=f' The author moved from position {trace["rank"]} to {position} because the list shows different lead papers first.'
    info['why']=why
    info['position']=position
    hit['explanation']=info
