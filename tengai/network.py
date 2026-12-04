"""Educational SMSC and gateway simulation. No carrier interface or real numbers.

Persistent SQLite queue, claim-once processing, simulated delivery receipts.
A process failure after calling the application is intentionally not replayed.
"""
import json
import hashlib
import time
from typing import Literal
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field

SERVICE = '7000'

class Envelope(BaseModel):
    message_id: str = Field(min_length=8, max_length=64, pattern=r'^[a-zA-Z0-9_-]+$')
    subscriber: str = Field(min_length=1, max_length=64, pattern=r'^[a-zA-Z0-9_-]+$')
    destination: str = SERVICE
    message: str = Field(min_length=1, max_length=480)
    mode: Literal['auto','shop','ask'] = 'auto'
    scenario: Literal['normal','gateway_offline','handset_offline'] = 'normal'

GSM_BASIC=set('@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !"#¤%&\'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà')
GSM_EXT=set('^{}\\[~]|€\f')
def segments(text):
    if not text: return {'encoding':'none','units':0,'segments':0}
    if all(c in GSM_BASIC or c in GSM_EXT for c in text):
        encoding='GSM-7'; costs=[2 if c in GSM_EXT else 1 for c in text]; single=160; multi=153
    else:
        encoding='Unicode'; costs=[len(c.encode('utf-16-le'))//2 for c in text]; single=70; multi=67
    units=sum(costs)
    if units<=single: count=1
    else:
        count=1; used=0
        for cost in costs:
            if used+cost>multi: count+=1; used=0
            used+=cost
    return {'encoding':encoding,'units':units,'segments':count}

def install(app,db,admin,assistant,message_class):
    def schema(c):
        c.executescript('''CREATE TABLE IF NOT EXISTS virtual_sms(id TEXT PRIMARY KEY, subscriber TEXT NOT NULL, destination TEXT NOT NULL, body TEXT NOT NULL, mode TEXT NOT NULL, scenario TEXT NOT NULL, status TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL, reply TEXT, trace TEXT);
        CREATE TABLE IF NOT EXISTS virtual_sms_events(seq INTEGER PRIMARY KEY AUTOINCREMENT, message_id TEXT NOT NULL, stage TEXT NOT NULL, detail TEXT NOT NULL, created REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS virtual_sms_events_message ON virtual_sms_events(message_id,seq);''')
    def event(c,id,stage,detail):
        c.execute('INSERT INTO virtual_sms_events(message_id,stage,detail,created) VALUES(?,?,?,?)',(id,stage,detail,time.time()))
    def get(c,id):
        r=c.execute('SELECT * FROM virtual_sms WHERE id=?',(id,)).fetchone()
        if not r: raise HTTPException(404,'Unknown simulated message')
        return r
    def view(c,id):
        r=dict(get(c,id)); events=[dict(x) for x in c.execute('SELECT stage,detail,created FROM virtual_sms_events WHERE message_id=? ORDER BY seq',(id,))]
        return {'id':id,'subscriber':'V-'+r['subscriber'],'destination':r['destination'],'status':r['status'],'scenario':r['scenario'],'created':r['created'],'elapsed_ms':round((r['updated']-r['created'])*1000,2),'inbound':segments(r['body']),'outbound':segments(r['reply'] or ''),'reply':r['reply'] if r['status']=='delivered' else None,'trace':json.loads(r['trace']) if r['trace'] else {},'events':events,'simulated':True}
    def update(c,id,status):
        c.execute('UPDATE virtual_sms SET status=?,updated=? WHERE id=?',(status,time.time(),id))
    @app.post('/api/network/submit',dependencies=[Depends(admin)])
    def submit(m:Envelope):
        if m.destination!=SERVICE: raise HTTPException(422,'Only the fictional TENGAI address 7000 is routed in this lab')
        if not m.message.strip(): raise HTTPException(422,'Empty SMS')
        with db() as c:
            schema(c); c.execute("BEGIN IMMEDIATE"); now=time.time(); changed=c.execute('INSERT OR IGNORE INTO virtual_sms(id,subscriber,destination,body,mode,scenario,status,created,updated) VALUES(?,?,?,?,?,?,?,?,?)',(m.message_id,m.subscriber,m.destination,m.message.strip(),m.mode,m.scenario,'queued',now,now)).rowcount
            r=get(c,m.message_id)
            if not changed and (r['subscriber'],r['destination'],r['body'],r['mode'],r['scenario'])!=(m.subscriber,m.destination,m.message.strip(),m.mode,m.scenario): raise HTTPException(409,'Message ID already used for a different envelope')
            if changed:
                event(c,m.message_id,'mobile_originated','Virtual handset submitted SMS')
                event(c,m.message_id,'smsc_accepted','Virtual SMSC accepted and stored envelope')
                event(c,m.message_id,'queued','Persistent queue committed; awaiting gateway dispatch')
            return view(c,m.message_id)
    @app.post('/api/network/messages/{id}/process',dependencies=[Depends(admin)])
    def process(id:str):
        with db() as c:
            schema(c); c.execute("BEGIN IMMEDIATE"); r=get(c,id)
            if r['status']=='queued' and r['scenario']=='gateway_offline' and not c.execute("SELECT 1 FROM virtual_sms_events WHERE message_id=? AND stage='gateway_restored'",(id,)).fetchone():
                update(c,id,'gateway_blocked');event(c,id,'gateway_blocked','Simulated gateway outage; no AI or commerce action executed');return view(c,id)
            # Only one worker can claim a given message. No automatic replay after uncertain processing.
            if not c.execute("UPDATE virtual_sms SET status='processing',updated=? WHERE id=? AND status='queued'",(time.time(),id)).rowcount: return view(c,id)
            event(c,id,'gateway_routed','Virtual gateway dispatched to TENGAI service adapter');event(c,id,'ai_processing','Application processing started')
        try:
            result=assistant(message_class(customer='virtual_'+hashlib.sha256(r['subscriber'].encode()).hexdigest()[:48],message=r['body'],mode=r['mode']))
            reply=result['reply']; trace=result['trace']
            with db() as c:
                c.execute('UPDATE virtual_sms SET reply=?,trace=? WHERE id=?',(reply,json.dumps(trace),id))
                event(c,id,'ai_completed','Application returned: '+str(trace.get('source','backend'))[:120])
                if not reply:
                    update(c,id,'suppressed');event(c,id,'suppressed','No outbound message (e.g. subscriber opted out)')
                else:
                    event(c,id,'mobile_terminated','Virtual SMSC accepted application reply')
                    if r['scenario']=='handset_offline':
                        update(c,id,'delivery_pending');event(c,id,'delivery_pending','Simulated handset unreachable; reply stored for delivery')
                    else:
                        update(c,id,'delivered');event(c,id,'delivery_receipt','Simulated delivery receipt; not a carrier acknowledgement')
                return view(c,id)
        except Exception:
            with db() as c:
                update(c,id,'failed_uncertain');event(c,id,'failed_uncertain','Processing interrupted; reconcile before sending any new purchase confirmation');return view(c,id)
    @app.post('/api/network/messages/{id}/restore',dependencies=[Depends(admin)])
    def restore(id:str):
        with db() as c:
            schema(c); c.execute("BEGIN IMMEDIATE"); r=get(c,id)
            if r['status']=='gateway_blocked':
                update(c,id,'queued');event(c,id,'gateway_restored','Virtual link restored; ready for dispatch')
            elif r['status']=='delivery_pending':
                update(c,id,'delivered');event(c,id,'delivery_receipt','Simulated handset restored; stored reply delivered without rerunning AI or checkout')
            return view(c,id)
    @app.get('/api/network/messages/{id}',dependencies=[Depends(admin)])
    def detail(id:str):
        with db() as c: schema(c);return view(c,id)
    @app.get('/api/network',dependencies=[Depends(admin)])
    def overview():
        with db() as c:
            schema(c);counts={r['status']:r['n'] for r in c.execute('SELECT status,count(*) n FROM virtual_sms GROUP BY status')};recent=[dict(r) for r in c.execute('SELECT id,subscriber,destination,status,created,updated,scenario FROM virtual_sms ORDER BY created DESC LIMIT 50')];return {'simulated':True,'service':SERVICE,'total':sum(counts.values()),'counts':counts,'recent':recent}

    def retailer_id(name): return hashlib.sha256(name.encode()).hexdigest()[:20]
    @app.get('/api/network/retailers',dependencies=[Depends(admin)])
    def retailers():
        with db() as c:
            rows=c.execute('SELECT merchant,count(*) listings FROM products GROUP BY merchant ORDER BY merchant').fetchall()
            return {'simulated':True,'retailers':[{'id':retailer_id(r['merchant']),'name':r['merchant'],'listings':r['listings'],'orders':c.execute('SELECT count(*) FROM orders o JOIN products p ON p.id=o.product_id WHERE p.merchant=?',(r['merchant'],)).fetchone()[0]} for r in rows]}
    @app.get('/api/network/retailers/{id}/orders',dependencies=[Depends(admin)])
    def retailer_orders(id:str):
        with db() as c:
            name=next((r[0] for r in c.execute('SELECT DISTINCT merchant FROM products') if retailer_id(r[0])==id),None)
            if name is None: raise HTTPException(404,'Unknown simulated retailer')
            rows=c.execute('SELECT o.id,p.name product,p.location,o.qty,o.cents,o.status FROM orders o JOIN products p ON p.id=o.product_id WHERE p.merchant=? ORDER BY o.created DESC LIMIT 100',(name,)).fetchall()
            return {'simulated':True,'merchant':name,'orders':[dict(r) for r in rows]}
