"""Local collaborator search. Every result carries its own publication evidence."""
from pathlib import Path
from collections import Counter
import json,math,re,time
import numpy as np
from sklearn.preprocessing import normalize
from sklearn.decomposition import TruncatedSVD
from threadpoolctl import threadpool_limits
from scipy.sparse import save_npz,load_npz
from keyword_index import vector,terms
from semantic import matrix
from encode_titles import read,used,REV,Encoder
from abstract_features import collect

METHODS=('keyword','lsa','hybrid','bm25','e5','fusion','abstract')
def words(text):
    return re.findall(r'(?u)\b\w\w+\b',text.lower())

def bm_weights(bags):
    """Robertson BM25 with positive IDF. One document per paper."""
    n=len(bags)
    df=Counter(t for bag in bags for t in bag)
    avg=sum(sum(bag.values()) for bag in bags)/n
    cols={t:i for i,t in enumerate(sorted(df))}
    def row(bag):
        length=sum(bag.values())
        return {t:math.log1p((n-df[t]+.5)/(df[t]+.5))*f*2.2/(f+1.2*(.25+.75*length/avg))
                for t,f in bag.items()}
    return cols,matrix((row(bag) for bag in bags),cols).tocsc()

def order(scores):
    return [int(i) for i in np.argsort(-scores,kind='stable') if scores[i]>1e-12]

def fusion(lists,n):
    ans=np.zeros(n)
    for ranking in lists:
        for rank,i in enumerate(ranking[:100],1):ans[i]+=1/(60+rank)
    return ans

def prepare(reader=read):
    f,docs,p=reader()
    keys=sorted(docs)
    cache=f/'lsa128'
    cache.mkdir(exist_ok=True)
    df=Counter(t for k in keys for t in set(terms(docs[k]['title'])))
    idf={t:1+math.log((len(keys)+1)/(n+1)) for t,n in sorted(df.items()) if n>=2}
    cols={t:i for i,t in enumerate(idf)}
    x=matrix((vector(docs[k]['title'],idf) for k in keys),cols)
    with threadpool_limits(limits=1):
        basis=TruncatedSVD(n_components=128,n_iter=7,random_state=42).fit(x).components_.T.astype('float32')
    np.save(cache/'basis.npy',basis)
    save_npz(cache/'tfidf.npz',x)
    (cache/'idf.json').write_text(json.dumps(idf))
    print('TF-IDF',x.shape,'LSA',basis.shape)

class Discovery:
    def __init__(self,reader=read,allowed=None,features=None,title_vectors=None):
        f,self.docs,p=reader()
        self.folder=f
        self.keys=used(p)
        self.people={a:r for a,r in p.items() if len(r)>=3 and (allowed is None or a in allowed)}
        self.ids=list(self.people)
        self.authors={a:i for i,a in enumerate(self.ids)}
        self.lookup={k:i for i,k in enumerate(self.keys)}
        self.positions=np.array([self.lookup[k] for r in self.people.values() for k,*_ in r])
        self.starts=np.cumsum([0]+[len(r) for r in self.people.values()])[:-1]
        self.titles=[self.docs[k]['title'] for k in self.keys]
        bags=[Counter(words(t)) for t in self.titles]
        self.bm=bm_weights(bags)
        prior=collect()[0] if features is None else features
        self.features={k:prior.get(k,{'terms':{}}) for k in self.keys}
        self.extra=bm_weights([bag+Counter(self.features[k]['terms']) for k,bag in zip(self.keys,bags)])
        cache=f/'lsa128'
        self.idf=json.loads((cache/'idf.json').read_text())
        self.cols={t:i for i,t in enumerate(self.idf)}
        self.basis=np.load(cache/'basis.npy')
        self.x=load_npz(cache/'tfidf.npz')[[i for i,k in enumerate(sorted(self.docs)) if k in self.lookup]]
        self.y=normalize(self.x@self.basis)
        membership=matrix(({k:1 for k,*_ in r} for r in self.people.values()),self.lookup)
        self.profiles=normalize(membership@self.x)
        self.latent=normalize(self.profiles@self.basis)
        self.neural=np.load(title_vectors or f/REV/'titles.npy',mmap_mode='r',allow_pickle=False)
        if self.neural.shape!=(len(self.keys),384) or not np.isfinite(self.neural).all():raise ValueError('Embedding shape')
        self.encoder=Encoder()

    def best(self,papers):
        return np.maximum.reduceat(papers[self.positions],self.starts)

    def score(self,q):
        q=' '.join(q.split())
        if not words(q):return {}
        output={}
        def bm(data):
            cols,x=data
            ii=[cols[w] for w in sorted(set(words(q))) if w in cols]
            return np.asarray(x[:,ii].sum(axis=1)).ravel()
        v=matrix([vector(q,self.idf)],self.cols)
        z=normalize(v@self.basis)[0]
        word=(self.profiles@v.T).toarray().ravel()
        term=(self.x@v.T).toarray().ravel()
        latent=self.latent@z
        topical=self.y@z
        output['keyword']=(word,term)
        output['lsa']=(latent,topical)
        output['hybrid']=(.5*(word+latent) if z.any() else word,.5*(term+topical) if z.any() else term)
        for name,data in [('bm25',self.bm),('abstract',self.extra)]:
            docs=bm(data)
            output[name]=(self.best(docs),docs)
        query=self.encoder.encode([q])[0]
        sims=self.neural@query
        output['e5']=(self.best(sims),sims)
        output['fusion']=(fusion([order(output[m][0]) for m in ('bm25','e5')],len(self.ids)),None)
        return output

    def results(self,q,method,limit=10,scores=None):
        if scores is None:scores=self.score(q)
        if not scores:return []
        vector_scores,paper_scores=scores[method]
        hits=[]
        for i in order(vector_scores)[:limit]:
            a=self.ids[i]
            items=self.people[a]
            pos=[self.lookup[k] for k,*_ in items]
            def strongest(v):return int(np.argmax(v[pos]))
            if method=='fusion':
                picks=list(dict.fromkeys(strongest(scores[m][1]) for m in ('bm25','e5') if scores[m][0][i]>0))
            else:picks=[strongest(paper_scores)]
            sequence=picks+[j for j in range(len(items)) if j not in picks]
            evidence=[]
            for j in sequence:
                k,names,joint=items[j]
                doc=self.docs[k]
                matched=sorted(set(words(q))&set(words(doc['title'])))
                extra=sorted(set(words(q))&self.features[k]['terms'].keys()) if method=='abstract' else []
                evidence.append(dict(id=k,title=doc['title'],date=doc['date'],doi=doc['doi'],institutions=names,
                         joint=joint,matched=matched,extra=extra,support=j in picks))
            hits.append(dict(id=a,score=float(vector_scores[i]),papers=evidence))
        return hits

if __name__=='__main__':prepare()
