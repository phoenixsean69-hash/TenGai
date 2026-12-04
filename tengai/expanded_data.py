"""Synthetic template families; native-speaker review is still required."""
import random
from .data import PRODUCTS,PLACES,PATTERNS,tokens
# Each row: training families | separate validation and test families.
TRAIN={
'buy':'please get me {p} in {l}|need to purchase {q} {p}|find a shop selling {p} around {l}|who has {p} available near {l}|can you find some {p} for me|I need {p} for my home|looking to buy {p} not sell it|I would like to order {p} in {l}|where do I buy {p}|get {q} of {p} for less than ${b}|ndirikuda kutenga {p} mu {l}|nditsvagire {p} pedyo ne{l}|ndoda {q} ye{p}|ndoda {q} dze{p}|ndingawanepi {p} mu{l}|pane shop ine {p} here mu {l}|ndine ${b} ndoda {p}|ngifuna {p} e{l}|ngicela ukuthenga {p}|ngingayithola ngaphi {p} e {l}|ngidinga {q} {p}|need {p} pls|wana buy {p}|find a supplier of {p}',
'sell':'I want to sell {q} {p} in {l}|I am selling {p} not buying|find customers for my {p}|where can I advertise my {p}|I have some {p} to offer|please list my {p} for sale|my stock of {p} is for sale|looking for buyers for {p}|who will buy my {p}|I supply {p} in {l}|ndine {q} {p} dzekutengesa mu{l}|ndiri kutengesa {p} mu {l}|nditsvagire vatengi ve{p}|ndoda kutengesa {p}|pane anoda kutenga {p} dzangu|ndine {p} dziri for sale|ngithengisa {p} e{l}|ngifuna ukuthengisa {p}|ngilama {q} {p} engizithengisayo|ngidinga abathengi be{p}|sell my {p} pls|got {q} {p} to sell|wanna sell {p}|advertise {p} at ${b}',
'compare':'how much does {p} cost around {l}|which store has the lowest price for {p}|show me the prices of {p}|what is the price difference for {p}|I need a price quote for {q} {p}|find the cheapest offer for {p}|price list for {p} near {l}|is {p} cheaper elsewhere|compare {p} across stores|mutengo we{p} imarii|{p} inoita marii mu{l}|ndiratidze mitengo ye{p}|ndiani ane {p} yakachipa|ngifuna ukwazi intengo ye{p}|{p} kubiza malini e{l}|intengo ye {p} ingakanani|hw much is {p}|cost of {q} {p}',
 'track':'check the delivery of my {p}|where is the parcel with my {p}|has the order for {p} been dispatched|show my last purchase|what happened to my order|is my order ready for collection|when can I collect my order|tell me the status of my purchase|any update on my delivery|track my {p} order|order ye{p} yangu yasvika here|order yangu iri kupi|ndoda kuziva kuti order yangu yasvika here|ndingatora order yangu rinhi|ko zvinhu zvandakatenga zvava kupi|iphi i oda yami|i oda yami isifikile yini|ngingayithatha nini i oda yami|ngifuna ukulandelela i oda yami|track my parcel',
 'help':'can someone explain the service|what is this marketplace for|how can I shop using sms|show me how to use the service|hello can you assist me|I need some guidance|what commands are available|how do I get started with tengai|can you help me please|good morning how are you|mhoro ndibatsirewo|makadii ndingashandisa sei izvi|ndodzvanya chii kuti nditange|ndiratidzei mashandiro azvo|sawubona ngicela usizo|ngisebenzisa njani lokhu|ngiqala njani|ngicela ungisize|hi there can u help|how does sms shopping work',
 'cancel':'please cancel my purchase of {p}|I changed my mind about my order|do not proceed with my order|I want to withdraw my order|stop the order for {p}|I do not want the order anymore|remove my pending purchase|please call off the transaction|I no longer need my order|handichadi order ye{p}|bvisai order yangu|ndoda kukanzura order|regai kutumira order yangu|ndachinja pfungwa pamusoro peorder|angisafuni i oda yami|ngifuna ukukhansela i oda|yekelani i oda yami|susa i oda yami|cancel my order pls|dont process my order',
 'unknown':'who is the president|tell me about the moon|write a poem about {l}|what is the weather in {l}|who won the football match|how do I bake a cake|calculate the area of a circle|sing me a song|what is the time in {l}|write some python code|ndoda kunzwa nyaya|mamiriro ekunze mu{l}|nditsanangurire masvomhu|ndoda kuziva zvemitambo|ndinyorere nhetembo|ngicela indaba|isimo sezulu e{l}|ngifuna ukwazi ngebhola|ngiculele ingoma|solve this equation'}
VALID={
'buy':'please source {p} for me at {l}|can I purchase {p} today|ndingawana {p} kupi mu{l}|ngicela ukungitholela {p} e{l}|need a store with {p}',
'sell':'help me find people to buy my {p}|I wish to offer {p} to customers|ndirikuda vatengi ve{p}|ngifuna abathengi be{p}|I am a vendor with {p}',
'compare':'what are merchants asking for {p}|show affordable prices for {p}|ndoda kuziva mutengo we{p}|ngicela intengo ye{p}|whats the going price of {p}',
 'track':'can you locate my previous order|is the delivery on its way|ndirikutevera order yangu|i oda yami ikuphi manje|check if my goods are ready',
 'help':'explain how to begin|I am new to this service|ndingatanga sei|ngicela ukwazi ukuthi isebenza njani|show me the available commands',
 'cancel':'please undo the pending order|I want the purchase stopped|ndoda kuti order yangu imire|angisathandi ukuqhubeka le oda|I would like to cancel the transaction',
 'unknown':'what is the population of {l}|tell me a historical fact|ndoda kudzidza geography|ngifuna ukwazi ngekhompyutha|write a birthday message'}
TEST={
'buy':'could you locate a merchant with {p} in {l}|I am trying to get hold of {q} {p}|I need to find somewhere to purchase {p}|ndibatsire kuwana {p} mu{l}|ndingawane {p} kupi nhasi|ngabe ngingathenga {p} e{l}|ngiswela {p} ngicela ukuthenga|shop with {p} anywhere around {l}',
'sell':'I would like customers for the {p} I produce|can you connect me to someone who buys my {p}|I want to offer my {p} on here|ndibatsire kuwana vanotenga {p} dzangu|ndiri kutsvaga musika we{p} yangu|ngifuna ukutholela {p} yami abathengi|ngiletha {p} ezithengiswayo|any buyers interested in my {p}',
'compare':'what is a reasonable price to pay for {p}|can you show which merchant offers {p} for less|how much would {q} of {p} set me back|ndiani anotengesa {p} nemutengo uri nani|ndinoda kuenzanisa mitengo ye{p}|yisiphi isitolo esile {p} eshibhile|ngizakhokha malini nge{p}|tell me the current asking price for {p}',
 'track':'any idea when the parcel I ordered will arrive|can I see progress on my recent purchase|did the shop prepare my order yet|zvandakaodha zvava kupi|ndingaziva sei kuti order yangu yafamba|impahla engiyi odile isifikile na|ngithola nini izinto engizithengileyo|is my purchase ready to pick up',
 'help':'could you guide a first time user|I have never used this before what do I do|show me what the service can help with|ndiri mutsva ndotangira papi|nditsanangurire nzira yekushandisa izvi|ngimusha lapha ngiqala ngaphi|ngicela incazelo yokusebenzisa lokhu|can you walk me through the service',
 'cancel':'I wish to back out of the purchase|please halt the pending transaction|I have decided against this order|ndasarudza kusatora order yacho|ndapota musazoendesa order yangu|angisafuni ukuqhubeka ngokuthenga lokhu|ngicela i oda ingaqhubeki|I want to revoke my purchase',
 'unknown':'who invented the telephone|explain why the sky is blue|what is the latest sports score|nditsanangurire nhoroondo ye{l}|ndinyorere tsamba yekubasa|ngitshele imbali ye{l}|ngifuna ukufunda ngomhlaba|can you recommend a movie'}
GENERIC=['sweetener','cleaning supplies','building materials','food','lighting equipment','groceries','farm inputs','grain']
def make(split):
 r=random.Random({'train':728,'valid':817,'test':993}[split]); templates={'train':TRAIN,'valid':VALID,'test':TEST}[split]; out={}
 for intent,families in templates.items():
  fs=families.split('|')+ (PATTERNS[intent][0] if split=='train' else [])
  for f in fs:
   for _ in range(36 if split=='train' else 15):
    p=r.choice(GENERIC if intent in ('buy','compare') and r.random()<.14 else r.choice(list(PRODUCTS.values())))
    l=r.choice(PLACES); q=r.choice(['1','2','5','10','2kg','10 kg','2 bags','20']); b=r.choice([1,2,5,8,15,25,60]); s=f.format(p=p,l=l,q=q,b=b)
    if split=='train' and r.random()<.17: s=s.replace('please','pls').replace('Please','Pls').replace('you','u').replace('ndirikuda','ndkuda')
    ts=tokens(s); tags=['O']*len(ts)
    for val,kind in [(p,'product'),(l,'location')]:
     v=tokens(val)
     for i in range(len(ts)-len(v)+1):
      t=ts[i:i+len(v)]
      if t==v or (len(t)==len(v) and t[1:]==v[1:] and any(t[0]==prefix+v[0] for prefix in ('ye','dze','we','ne','ma','ku','se','mu','e','ve','be'))): tags[i:i+len(v)]=['B-'+kind]+['I-'+kind]*(len(v)-1)
    out.setdefault(' '.join(ts),{'text':s,'intent':intent,'tags':tags,'family':f})
 result=list(out.values()); r.shuffle(result); return result
