"""Offline NLLB-200 distilled 600M. Local non-commercial experiment only."""
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from .assets import NLLB as folder

class Translator:
    def __init__(self):
        self.t=Tokenizer.from_file(str(folder/'tokenizer.json'))
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=4
        def session(name):
            return ort.InferenceSession(str(folder/(name+'_model_quantized.onnx')),opt,providers=['CPUExecutionProvider'])
        self.enc=session('encoder')
        self.dec=session('decoder')
        self.src=self.t.token_to_id('kor_Hang')
        self.dst=self.t.token_to_id('eng_Latn')
        assert self.src and self.dst and self.t.token_to_id('</s>')==2
    def translate(self,q):
        ids=[self.src]+self.t.encode(q,add_special_tokens=False).ids+[2]
        if len(ids)>128:raise ValueError('Query too long')
        x=np.array([ids],dtype=np.int64)
        mask=np.ones_like(x)
        h=self.enc.run(None,dict(input_ids=x,attention_mask=mask))[0]
        seq=[2,self.dst]
        for _ in range(36):
            y=self.dec.run(['logits'],dict(input_ids=np.array([seq],dtype=np.int64),encoder_hidden_states=h,encoder_attention_mask=mask))[0]
            token=int(y[0,-1].argmax())
            if token==2:return self.t.decode(seq[2:]).strip()
            seq.append(token)
        return ''
