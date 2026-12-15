"""Fit local LSA on the portfolio vocabulary without using evaluation queries."""
import base64,hashlib
import numpy as np
from sklearn.decomposition import TruncatedSVD
from scipy.sparse import csr_matrix
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits
from keyword_index import vector
from acquire import CFG

def matrix(vectors,columns):
    data,idx,ptr=[],[],[0]
    for row in vectors:
        for term,x in row.items():
            data.append(x)
            idx.append(columns[term])
        ptr.append(len(data))
    return csr_matrix((data,idx,ptr),shape=(len(ptr)-1,len(columns)),dtype=float)

def train(db,index):
    titles=db.execute("""SELECT title FROM works WHERE title IS NOT NULL AND trim(title)<>''
        AND (title_key IS NULL OR title_key NOT IN (SELECT title_key FROM title_review))
        ORDER BY work_id""").fetchall()
    columns={t:i for i,t in enumerate(index['idf'])}
    x=matrix((vector(t,index['idf']) for t, in titles),columns)
    d=min(CFG['lsa_dimensions'],min(x.shape)-1)
    if d<1:raise ValueError('Insufficient title matrix')
    svd=TruncatedSVD(n_components=d,random_state=CFG['seed'],n_iter=7)
    people=index['profiles']
    with threadpool_limits(limits=1):
        svd.fit(x)
        basis=svd.components_.T.astype('<f4',order='C')
        profiles=normalize(matrix((p['weights'] for p in people.values()),columns)@basis)
    blob=basis.tobytes()
    return dict(size=d,weight=CFG['lsa_weight'],columns=columns,basis=base64.b64encode(blob).decode(),
                sha256=hashlib.sha256(blob).hexdigest(),vectors=dict(zip(people,profiles.tolist())))
