import json,random,time,copy
import numpy as np
import torch
from sklearn.metrics import f1_score,accuracy_score,confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from tengai.expanded_data import make
from tengai.data import INTENTS,TAGS,tokens
from tengai.model import Neni,ROOT,WEIGHTS
from train import tensorize

def key(r): return ' '.join(tokens(r['text']))
def predict(model,tensors):
 w,c,l,y,z=tensors; aa=[];bb=[];model.eval()
 with torch.inference_mode():
  for i in range(0,len(w),128):
   a,b=model(w[i:i+128],c[i:i+128],l[i:i+128]); aa.append(a);bb.append(b)
 return torch.cat(aa),torch.cat(bb)
def scores(a,b,tensors):
 y,z=tensors[3:]; p=a.argmax(-1); t=b.argmax(-1); mask=z!=-100
 return dict(intent_accuracy=round(accuracy_score(y,p),4),intent_macro_f1=round(f1_score(y,p,labels=list(range(len(INTENTS))),average='macro',zero_division=0),4),entity_token_macro_f1=round(f1_score(z[mask],t[mask],labels=list(range(1,len(TAGS))),average='macro',zero_division=0),4))
def main():
 torch.set_num_threads(2);torch.manual_seed(42);random.seed(42)
 tr=make('train'); keys={key(x) for x in tr}; v=[x for x in make('valid') if key(x) not in keys]; keys.update(map(key,v)); test=[x for x in make('test') if key(x) not in keys]
 oldtrain=[json.loads(s) for s in (ROOT/'models/synthetic_train.jsonl').read_text().splitlines()]; oldkeys={key(x) for x in oldtrain}; test=[x for x in test if key(x) not in oldkeys]
 print('Rows',len(tr),len(v),len(test),flush=True)
 a,b,c=tensorize(tr),tensorize(v),tensorize(test); old=Neni();old.load_state_dict(torch.load(ROOT/'models/neni_original.pt',map_location='cpu',weights_only=True)); old.eval(); oldscore=scores(*predict(old,c),c)
 baseline=make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(2,5),min_df=2,sublinear_tf=True),LogisticRegression(max_iter=300,C=4));baseline.fit([x['text'] for x in tr],[x['intent'] for x in tr]);bp=baseline.predict([x['text'] for x in test]); truth=[x['intent'] for x in test]; bs={'intent_accuracy':round(accuracy_score(truth,bp),4),'intent_macro_f1':round(f1_score(truth,bp,labels=INTENTS,average='macro',zero_division=0),4)}
 model=Neni();opt=torch.optim.AdamW(model.parameters(),lr=.003,weight_decay=.01); hist=[]; best=-1; beststate=None
 counts=torch.bincount(a[3],minlength=len(INTENTS)).float(); weights=1/counts[a[3]]
 for ep in range(10):
  model.train(); losses=[]
  for ids in torch.multinomial(weights,len(tr),replacement=True).split(96):
   w,ch,l,y,z=[t[ids] for t in a]; n=int(l.max());w=w[:,:n];ch=ch[:,:n];z=z[:,:n];w=w.masked_fill((torch.rand(w.shape)<.12)&(w!=0),0)
   ai,bi=model(w,ch,l); loss=torch.nn.functional.cross_entropy(ai,y,label_smoothing=.05)+torch.nn.functional.cross_entropy(bi.flatten(0,1),z.flatten(),ignore_index=-100);opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),2.);opt.step();losses.append(loss.item())
  hist.append(round(float(np.mean(losses)),4)); s=scores(*predict(model,b),b); rank=s['intent_macro_f1']+.5*s['entity_token_macro_f1']; print(ep+1,hist[-1],s,flush=True)
  if rank>best: best=rank;beststate=copy.deepcopy(model.state_dict());bestep=ep+1
 model.load_state_dict(beststate); model.eval(); av,bv=predict(model,b); at,bt=predict(model,c); y=c[3]
 ts=np.linspace(.55,3,100); nll=[torch.nn.functional.cross_entropy(av/float(t),b[3]).item() for t in ts]; temp=float(ts[int(np.argmin(nll))]);
 def cal(logits,t):
  probs=(logits/t).softmax(-1); conf,pr=probs.max(-1); correct=(pr==y); return {'nll':round(torch.nn.functional.cross_entropy(logits/t,y).item(),4),'mean_confidence':round(conf.mean().item(),4),'accuracy':round(correct.float().mean().item(),4),'high_confidence_errors':int(((conf>=.78)&~correct).sum()),'coverage_at_078':round((conf>=.78).float().mean().item(),4)}
 out=ROOT/'models'; torch.save(model.state_dict(),out/'neni_candidate.pt'); times=[]
 for i in range(110):
  w,ch,l=[x[i%len(test):i%len(test)+1] for x in c[:3]]; st=time.perf_counter()
  with torch.inference_mode(): model(w,ch,l)
  if i>=10: times.append((time.perf_counter()-st)*1000)
 m={'model':'TENGAI-Neni V1 (retrained candidate)','dataset':'Expanded AI-authored synthetic templates; distinct template families; no native-speaker or real-user validation','training_device':'cpu','train_examples':len(tr),'validation_examples':len(v),'test_examples':len(test),'parameters':sum(p.numel() for p in model.parameters()),'weights_bytes':(out/'neni_candidate.pt').stat().st_size,**scores(at,bt,c),'cpu_p95_ms':round(float(np.percentile(times,95)),2),'loss':hist,'labels':INTENTS,'confusion_matrix':confusion_matrix(y,at.argmax(-1),labels=list(range(len(INTENTS)))).tolist(),'best_epoch':bestep,'old_model_same_test':oldscore,'char_tfidf_baseline_same_test':bs,'temperature':temp,'raw_test_calibration':cal(at,1),'calibrated_test_calibration':cal(at,temp),'train_class_counts':{i:sum(x['intent']==i for x in tr) for i in INTENTS},'test_class_counts':{i:sum(x['intent']==i for x in test) for i in INTENTS}}
 for name,rows in [('expanded_train',tr),('expanded_valid',v),('expanded_test',test)]: (out/(name+'.jsonl')).write_text('\n'.join(json.dumps(x,ensure_ascii=False) for x in rows),encoding='utf-8')
 (out/'candidate_metrics.json').write_text(json.dumps(m,indent=2));print(json.dumps(m,indent=2),flush=True)
if __name__=='__main__':main()
