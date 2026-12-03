import json,time,random
import torch
from sklearn.metrics import f1_score,confusion_matrix,accuracy_score
from tengai.data import dataset,INTENTS,TAGS
from tengai.model import Neni,encode,ROOT,WEIGHTS,MAX
def tensorize(rows):
 xs=[encode(r['text']) for r in rows]; w,c,l=map(torch.tensor,zip(*xs)); y=torch.tensor([INTENTS.index(r['intent']) for r in rows]); z=torch.tensor([[TAGS.index(t) for t in r['tags'][:MAX]]+[-100]*max(0,MAX-len(r['tags'])) for r in rows]); return w,c,l,y,z
def main():
 torch.manual_seed(42); torch.set_num_threads(2); random.seed(42); device='cuda' if torch.cuda.is_available() else 'cpu'; model=Neni().to(device); opt=torch.optim.AdamW(model.parameters(),lr=.003); train=list({r['text']:r for r in dataset('train',180)}.values()); seen={r['text'] for r in train}; test=list({r['text']:r for r in dataset('test',45) if r['text'] not in seen}.values()); tensors=tensorize(train); hist=[]
 for epoch in range(14):
  model.train(); loss_sum=0; batches=0
  for ids in torch.randperm(len(train)).split(48):
   w,c,l,y,z=[t[ids].to(device) for t in tensors]; a,b=model(w,c,l); loss=torch.nn.functional.cross_entropy(a,y)+torch.nn.functional.cross_entropy(b.flatten(0,1),z.flatten(),ignore_index=-100); opt.zero_grad(); loss.backward(); opt.step(); loss_sum+=loss.item(); batches+=1
  hist.append(round(loss_sum/batches,4)); print('Epoch',epoch+1,hist[-1],flush=True)
 model=model.cpu().eval(); WEIGHTS.parent.mkdir(exist_ok=True); torch.save(model.state_dict(),WEIGHTS); w,c,l,y,z=tensorize(test)
 with torch.inference_mode():
  a,b=model(w,c,l); pred=a.argmax(-1); tag=b.argmax(-1); mask=z!=-100; times=[]
  for i in range(80):
   j=i%len(test); t=time.perf_counter(); model(w[j:j+1],c[j:j+1],l[j:j+1]); times.append((time.perf_counter()-t)*1000)
 metrics={'model':'TENGAI-Neni V1','dataset':'Synthetic, template-disjoint split; no human validation','training_device':device,'train_examples':len(train),'test_examples':len(test),'parameters':sum(p.numel() for p in model.parameters()),'weights_bytes':WEIGHTS.stat().st_size,'intent_accuracy':round(accuracy_score(y,pred),4),'intent_macro_f1':round(f1_score(y,pred,average='macro',zero_division=0),4),'entity_token_macro_f1':round(f1_score(z[mask],tag[mask],labels=list(range(1,len(TAGS))),average='macro',zero_division=0),4),'cpu_p95_ms':round(sorted(times)[int(.95*len(times))-1],2),'loss':hist,'labels':INTENTS,'confusion_matrix':confusion_matrix(y,pred,labels=list(range(len(INTENTS)))).tolist()}; (ROOT/'models'/'metrics.json').write_text(json.dumps(metrics,indent=2)); (ROOT/'models'/'synthetic_train.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in train),encoding='utf-8'); (ROOT/'models'/'synthetic_test.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in test),encoding='utf-8'); print(json.dumps(metrics,indent=2))
if __name__=='__main__': main()
