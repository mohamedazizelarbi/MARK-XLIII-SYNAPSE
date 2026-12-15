"""Phase 3. Sparse title TF-IDF for the portfolio snapshot only."""
import math
import re
from collections import Counter, defaultdict


def terms(text):
    words = re.findall(r'(?u)\b\w\w+\b', text.lower())
    return words + [a+' '+b for a,b in zip(words,words[1:])]


def unit(weights):
    norm = math.sqrt(sum(x*x for x in weights.values()))
    return {t:x/norm for t,x in weights.items()} if norm else {}


def vector(text, idf):
    return unit({t:(1+math.log(n))*idf[t] for t,n in Counter(terms(text)).items() if t in idf})


def fit(titles, members):
    df = Counter()
    for title in titles.values():
        df.update(sorted(set(terms(title))))
    idf = {t:1+math.log((1+len(titles))/(1+n)) for t,n in sorted(df.items()) if n>=2}
    profiles = {}
    for author, ids in sorted(members.items()):
        total = Counter()
        evidence = defaultdict(list)
        for pos,wid in enumerate(ids):
            v = vector(titles.get(wid,''),idf)
            total.update(v)
            for term in v:
                evidence[term].append(pos)
        # Normalising the sum cancels the common averaging factor.
        profiles[author] = dict(weights=unit(total), papers=dict(evidence))
    return dict(idf=idf, profiles=profiles, title_count=len(titles))


def index_for(db, groups):
    titles = dict(db.execute("""
        SELECT work_id,title FROM works WHERE title IS NOT NULL
        AND trim(title)<>'' AND (title_key IS NULL OR title_key NOT IN
        (SELECT title_key FROM title_review)) ORDER BY work_id
    """).fetchall())
    return fit(titles,groups)


def rank(index, query, depth=10):
    q = vector(query,index['idf'])
    hits = []
    for author,info in index['profiles'].items():
        score = sum(x*info['weights'].get(t,0) for t,x in q.items())
        if score>0:
            hits.append((author,score))
    return sorted(hits,key=lambda item:(-item[1],item[0]))[:depth]
