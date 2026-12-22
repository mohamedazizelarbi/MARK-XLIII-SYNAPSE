"""8.6C preview retrieval with the evidence safeguard used in the 8.6D comparison."""
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib, gzip, json, re
import numpy as np
from scipy.sparse import load_npz
from discovery import bm_weights
from encode_titles import Encoder
from .assets import INDEX
from .terms import clean, terms, translate, generic
from .translate import Translator


class Columns:
    """Query unordered BM25 features without storing the abstract vocabulary."""
    def __init__(self):
        self.ids=json.loads(gzip.decompress((INDEX/'columns.json.gz').read_bytes()))

    def __contains__(self, key):
        return hashlib.sha256(key.encode()).hexdigest() in self.ids

    def __getitem__(self, key):
        return self.ids[hashlib.sha256(key.encode()).hexdigest()]


def lexical(bag,cols,mat):
    idx=[cols[x] for x in sorted(bag) if x in cols]
    part=mat[:,idx]
    return np.asarray(part.sum(axis=1)).ravel(),np.asarray((part>0).sum(axis=1)).ravel()


class Search:
    def __init__(self):
        self.cat=json.loads(gzip.decompress((INDEX/'catalogue.json.gz').read_bytes()))
        self.docs=self.cat['documents']
        self.keys=sorted(self.docs)
        self.authors=defaultdict(list)
        for author in sorted(self.cat['profiles']):
            for work in self.cat['profiles'][author]:
                self.authors[work].append(author)
        self.bags=[Counter(terms(self.docs[k]['title'])) for k in self.keys]
        self.cols,self.bm=bm_weights(self.bags)
        self.acols,self.abm=Columns(),load_npz(INDEX/'weights.npz')
        self.models=[(Encoder(key=='small'),np.load(INDEX/(key+'.npy'),mmap_mode='r',allow_pickle=False))
                     for key in ('small','en')]
        if (self.abm.shape!=(len(self.keys),len(self.acols.ids)) or set(self.keys)!=set(self.authors)
            or any(mat.shape!=(len(self.keys),384) for _,mat in self.models)):
            raise ValueError('IEUM index dimensions do not match the catalogue')
        self.newer=np.array([self.docs[k]['date']>='2021' for k in self.keys])
        self.translator=None
        self.translate=lru_cache(maxsize=64)(self._translate)

    def _translate(self,q):
        if self.translator is None:
            self.translator=Translator()
        return self.translator.translate(q)


    def search(self,q,override=None):
        q=clean(q)
        if not q or len(q)>240 or (generic(q) and override is None):return 'invalid','',[]
        route,en=translate(q,self.translate,override)
        if not en or len(en)>400 or re.search('[가-힣]',en):return 'needs_translation','',[]
        bag=set(terms(en)) - {'technique','property','propertie','process','approach','techniques','method','reaction'}
        if not bag or generic(en):return 'unsupported',en,[]
        bm,t=lexical(bag,self.cols,self.bm)
        ab,a=lexical(bag,self.acols,self.abm)
        if not t.any() and not a.any():return 'unsupported',en,[]
        m,e=[mat@enc.encode([text])[0] for (enc,mat),text in zip(self.models,[q,en])]
        ranks={}
        for name,v in [('multi',m),('e5',e),('bm25',bm),('abstract',ab)]:
            ix=np.argsort(-v,kind='stable')[:150]
            r=np.zeros(len(v))
            r[ix]=(v[ix]>0)/(11+np.arange(len(ix)))
            ranks[name]=r
        # Count a concept once, even if present in both fields.
        union=t.copy()
        for w in bag:
            if w in self.acols:
                extra=self.abm[:,self.acols[w]].toarray().ravel()>0
                if w in self.cols:extra&=self.bm[:,self.cols[w]].toarray().ravel()==0
                union+=extra
        n=len(bag)
        agreement=(ranks['multi']>=1/18)&(ranks['e5']>=1/18)
        fused=ranks['multi']+ranks['e5']+ranks['bm25']
        direct=(t>0)&(fused>=.055)&(union/n>=.5)
        contextual=(a>0)&(union>=2)&(union/n>=.65)&(ranks['abstract']>0)&((t>=1)|(a==n))
        if (union.max()<min(2,n) or union.max()/n<.6) and not agreement.any():
            return 'unsupported',en,[]
        support=direct|contextual|agreement
        score=fused+.16*t/n+.10*union/n+.64*ranks['abstract']+.038*self.newer
        score=np.where(support,score,0)
        results=[];used=set()
        for i in np.argsort(-score,kind='stable'):
            if score[i]<=0 or score[i]<.50*score.max():break
            k=self.keys[i]
            author=next((x for x in self.authors[k] if x not in used),None)
            if not author:continue
            used.add(author)
            d=self.docs[k]
            found=bag & self.bags[i].keys()
            extra={w for w in bag-found if w in self.acols and self.abm[i,self.acols[w]]>0}
            missing=bag-found-extra
            related=bool(missing) or ('thermal' in bag and 'pv' in self.bags[i] and 'pv' not in bag)
            results.append(dict(author=author,name=self.cat['names'][author],work=k,title=d['title'],date=d['date'],
                institutions=self.cat['profiles'][author][k],source='https://doi.org/'+d['doi'] if d['doi'] else k,
                ranks={method:round(1/v[i]-10) for method,v in ranks.items() if v[i]},
                matched=sorted(found),abstract_terms=sorted(extra),missing=sorted(missing),
                evidence='related' if related else 'title and abstract' if extra else 'term coverage'))
            if len(results)==5:break
        visible=[h for h in results if h['matched'] or h['abstract_terms']]
        return ('unsupported' if results and not visible else route),en,visible
