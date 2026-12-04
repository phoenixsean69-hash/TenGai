from pathlib import Path
import hashlib,time,json,math
import torch
from torch import nn
from .data import INTENTS,TAGS,tokens
ROOT=Path(__file__).resolve().parents[1]; WEIGHTS=ROOT/'models'/'neni.pt'
MAX=40; CHARS=20; VOCAB=4096
def wid(s): return 1+int.from_bytes(hashlib.blake2b(s.encode(),digest_size=4).digest(),'little')%(VOCAB-1)
def encode(text):
 ts=tokens(text)[:MAX]; w=[wid(t) for t in ts]; c=[[min(ord(k),255)+1 for k in t[:CHARS]]+[0]*max(0,CHARS-len(t)) for t in ts]; return w+[0]*(MAX-len(w)), c+[[0]*CHARS]*(MAX-len(c)), max(1,len(ts))
class Neni(nn.Module):
 def __init__(self):
  super().__init__(); self.word=nn.Embedding(VOCAB,32,padding_idx=0); self.char=nn.Embedding(257,16,padding_idx=0); self.conv=nn.Conv1d(16,24,3,padding=1); self.gru=nn.GRU(56,48,batch_first=True,bidirectional=True); self.intent=nn.Linear(96,len(INTENTS)); self.tag=nn.Linear(96,len(TAGS))
 def forward(self,w,c,l):
  B,T,C=c.shape; a=self.char(c).reshape(B*T,C,16).transpose(1,2); a=self.conv(a).relu().amax(dim=2).reshape(B,T,24); x=torch.cat([self.word(w),a],dim=-1); packed=nn.utils.rnn.pack_padded_sequence(x,l.cpu(),batch_first=True,enforce_sorted=False); h,_=self.gru(packed); h,_=nn.utils.rnn.pad_packed_sequence(h,batch_first=True,total_length=T); mask=torch.arange(T,device=w.device)[None,:]<l.to(w.device)[:,None]; pool=(h*mask.unsqueeze(-1)).sum(1)/l.to(w.device).unsqueeze(-1); return self.intent(pool),self.tag(h)
class Predictor:
 def __init__(self, weights=WEIGHTS, metrics=None, source="Neni V1"):
  torch.set_num_threads(1); self.model=Neni(); self.model.load_state_dict(torch.load(weights,map_location='cpu',weights_only=True)); self.model.eval(); self.temperature=1.0; self.source=source
  metrics=metrics or ROOT/'models'/'metrics.json'
  if metrics.exists():
   value=float(json.loads(metrics.read_text()).get('temperature',1.0))
   if math.isfinite(value) and .1<=value<=10: self.temperature=value
 @torch.inference_mode()
 def predict(self,text):
  start=time.perf_counter(); w,c,l=encode(text); a,b=self.model(torch.tensor([w]),torch.tensor([c]),torch.tensor([l])); raw_probs=a.softmax(-1)[0]; probs=(a/self.temperature).softmax(-1)[0]; ts=tokens(text)[:MAX]; labels=[TAGS[i] for i in b[0,:len(ts)].argmax(-1).tolist()]; entities={}; cur=None
  for t,tag in zip(ts,labels):
   if tag.startswith('B-'): cur=tag[2:]; entities.setdefault(cur,[]).append(t)
   elif tag.startswith('I-') and cur==tag[2:]: entities[cur][-1]+=' '+t
   else: cur=None
  return {'intent':INTENTS[int(probs.argmax())],'confidence':round(float(probs.max()),4),'raw_confidence':round(float(raw_probs.max()),4),'temperature':round(self.temperature,4),'entities':entities,'latency_ms':round((time.perf_counter()-start)*1000,2),'source':self.source}
