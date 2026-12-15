"""Local CPU embeddings for eligible titles only. No network imports or remote code."""
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from e5_files import MODEL,setup,REV
def read():
    # The original acquisition pipeline belongs to the research workspace.
    from expansion import read as original
    return original()

class Encoder:
    def __init__(self,multilingual=False):
        if multilingual:
            from multilingual_files import DEST as model,setup as verify
            verify()
        else:
            setup()
            model=MODEL
        self.tokenizer=Tokenizer.from_file(str(model/'tokenizer.json'))
        pad='<pad>' if multilingual else '[PAD]'
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id(pad),pad_token=pad)
        self.tokenizer.enable_truncation(max_length=512)
        settings=ort.SessionOptions()
        settings.intra_op_num_threads=4
        self.session=ort.InferenceSession(str(model/'model.onnx'),settings,providers=['CPUExecutionProvider'])

    def encode(self,texts,prefix='query: '):
        batch=self.tokenizer.encode_batch([prefix+t for t in texts])
        ids=np.array([x.ids for x in batch],dtype=np.int64)
        mask=np.array([x.attention_mask for x in batch],dtype=np.int64)
        values={'input_ids':ids,'attention_mask':mask,'token_type_ids':np.zeros_like(ids)}
        h=self.session.run(None,{x.name:values[x.name] for x in self.session.get_inputs()})[0]
        v=(h*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]
        return (v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-12)).astype('float32')

def used(profiles):
    return sorted({k for rows in profiles.values() if len(rows)>=3 for k,*_ in rows})

def build(reader=read,multilingual=False):
    folder,docs,profiles=reader()
    keys=used(profiles)
    encoder=Encoder(multilingual)
    from multilingual_files import REV as multi_rev
    dest=folder/(multi_rev if multilingual else REV)
    dest.mkdir(exist_ok=True)
    order=sorted(range(len(keys)),key=lambda i:len(docs[keys[i]]['title']))
    v=np.empty((len(keys),384),dtype='float32')
    for j in range(0,len(keys),32):
        ix=order[j:j+32]
        cache=dest/f'{j}.npy'
        if not cache.exists():
            z=encoder.encode([docs[keys[i]]['title'] for i in ix],'passage: ')
            with cache.with_suffix('.tmp').open('wb') as f:np.save(f,z)
            cache.with_suffix('.tmp').replace(cache)
        v[ix]=np.load(cache)
        if j%640==0:print(j,len(keys),flush=True)
    assert np.allclose(np.linalg.norm(v,axis=1),1,atol=1e-5)
    np.save(dest/'titles.npy',v)
    print('Embedded',v.shape)
if __name__=='__main__':build()
