import random,re
PRODUCTS={'sugar':['sugar','shuga','ushukela'],'rice':['rice','mupunga','irayisi'],'maize meal':['maize meal','mealie meal','upfu','impuphu'],'cement':['cement','simende','usimende'],'maize':['maize','chibage','ummbila'],'chickens':['chickens','huku','inkukhu'],'fertilizer':['fertilizer','fertiliser','fetereza','umanyolo'],'solar panel':['solar panel','solar panels','masolar','amaphaneli'],'soap':['soap','sipo','insipho'],'cooking oil':['cooking oil','mafuta','amafutha']}
PLACES=['Bindura','Harare','Gokwe','Bulawayo','Mutare','Masvingo','Chinhoyi','Marondera']
INTENTS=['buy','sell','compare','track','help','cancel','unknown']
TAGS=['O','B-product','I-product','B-location','I-location']
PATTERNS={
'buy':(['I want {q} {p} under ${b} in {l}','ndoda {q} {p} under ${b} in {l}','ngifuna ukuthenga {q} {p} e {l}','ndiri kutsvaga {p} mu {l}','buy {q} {p} in {l}','ndoda {q} ye {p}','looking for {p} near {l}','ndoda {p}','$ {b} budget need {p} in {l}','ngicela {p} e {l}'],['where can I get {p} near {l}','ndirikuda {q} {p} pedyo ne {l}','ngidinga {p} e {l}','can I buy {q} {p} under ${b}']),
'sell':(['I have {q} {p} for sale in {l}','ndine {q} {p} dzekutengesa mu {l}','sell {p} in {l}','ngithengisa {p} e {l}','want to list {q} {p}','$ {b} each for my {p}','ndne {p} for sale'],['who wants to buy my {p} in {l}','ndoda kutengesa {p} mu {l}','ngilama {p} okuthengisa']),
'compare':(['compare prices of {p} in {l}','how much is {p} in {l}','h much {p}','{p} price in {l}','mutengo we {p} mu {l}','malini {p} e {l}','cheapest {p} near {l}','price check {p}'],['which shop has cheaper {p}','{p} in {l} costs how much','zimalini {p}']),
 'track':(['track order TG123','where is my order','order status please','order yangu yasvika here','iphi i order yami','check my order'],['has my order arrived','ndirikutsvaga status ye order','when is my order coming']),
 'help':(['help','hello','hi','mhoro','sawubona','how does this work','what can you do'],['need assistance','how do I use this','ndibatsirei']),
 'cancel':(['cancel my order','cancel order TG123','handichadi order yangu','stop my order','khansela i order','cancel purchase'],['I no longer want this order','please cancel order','handichadi kutenga']),
 'unknown':(['tell me a joke','weather tomorrow','football results','sing a song','write an essay','what is the capital','random words'],['tell me a story','solve my homework','who won the match'])}
def tokens(s): return re.findall(r"\w+|[^\w\s]",s.lower(),flags=re.UNICODE)
def dataset(split,n=240):
 r=random.Random(71 if split=='train' else 991); out=[]
 for intent,(train,test) in PATTERNS.items():
  for _ in range(n):
   p=r.choice(r.choice(list(PRODUCTS.values()))); l=r.choice(PLACES); q=r.choice(['1','2','5','10','2kg','10kg','2 bags','20']); b=r.choice([5,8,15,25,60]); s=r.choice(train if split=='train' else test).format(p=p,l=l,q=q,b=b); ts=tokens(s); tags=['O']*len(ts)
   for val,kind in [(p,'product'),(l,'location')]:
    v=tokens(val)
    for i in range(len(ts)-len(v)+1):
     if ts[i:i+len(v)]==v: tags[i:i+len(v)]=['B-'+kind]+['I-'+kind]*(len(v)-1)
   out.append({'text':s,'intent':intent,'tags':tags})
 r.shuffle(out); return out
