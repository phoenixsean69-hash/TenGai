import os, tempfile, unittest, uuid
from pathlib import Path
from unittest.mock import patch, Mock
from fastapi.testclient import TestClient
if 'tengai.app' not in __import__('sys').modules: os.environ['TENGAI_DB']=str(Path(tempfile.mkdtemp())/'network.sqlite3')
from tengai.app import app, init, db
from tengai.network import segments
from tengai import intelligence as ai

class VirtualNetworkTests(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  for p in [patch('tengai.app.DB',Path(tmp.name)/'db.sqlite3'),patch.dict(os.environ,{'CAIMEX_ENABLED':'0','ADMIN_TOKEN':''})]:p.start();self.addCleanup(p.stop)
  ai.MEM.clear();init();self.c=TestClient(app)
 def submit(self,text,subscriber='alice',mode='shop',scenario='normal',id=None):
  payload={'message_id':id or uuid.uuid4().hex,'subscriber':subscriber,'message':text,'mode':mode,'scenario':scenario}
  r=self.c.post('/api/network/submit',json=payload);self.assertEqual(r.status_code,200,r.text);return r.json()
 def action(self,id,action):
  r=self.c.post(f'/api/network/messages/{id}/{action}');self.assertEqual(r.status_code,200,r.text);return r.json()
 def send(self,text,**kwargs):return self.action(self.submit(text,**kwargs)['id'],'process')
 def test_lifecycle_and_real_commerce(self):
  x=self.submit('Ndoda 2kg yeshuga under $5 in Bindura');self.assertEqual(x['status'],'queued');self.assertIsNone(x['reply']);self.assertEqual(self.c.get('/api/orders').json(),[])
  x=self.action(x['id'],'process');self.assertEqual(x['status'],'delivered');self.assertIn('$3.60',x['reply']);self.assertEqual([e['stage'] for e in x['events']],['mobile_originated','smsc_accepted','queued','gateway_routed','ai_processing','ai_completed','mobile_terminated','delivery_receipt']);self.assertTrue(x['simulated'])
  self.assertIn('Reply YES',self.send('1')['reply']);x=self.send('YES');self.assertIn('UNPAID',x['reply']);self.assertEqual(len(self.c.get('/api/orders').json()),1)
  self.action(x['id'],'process');self.assertEqual(len(self.c.get('/api/orders').json()),1)
 def test_duplicate_envelope(self):
  x=self.submit('hello',id='duplicate-id');y=self.submit('hello',id='duplicate-id');self.assertEqual(x['events'],y['events'])
  r=self.c.post('/api/network/submit',json={'message_id':'duplicate-id','subscriber':'alice','message':'changed','mode':'shop'});self.assertEqual(r.status_code,409)
  self.assertEqual(self.c.get('/api/network').json()['total'],1)
 def test_gateway_failure_and_restore(self):
  x=self.submit('Ndoda 2kg sugar under $5 in Bindura',scenario='gateway_offline');id=x['id'];x=self.action(id,'process');self.assertEqual(x['status'],'gateway_blocked');self.assertIsNone(x['reply']);self.assertFalse(x['trace']);self.assertEqual(self.action(id,'restore')['status'],'queued');self.assertEqual(self.action(id,'process')['status'],'delivered');self.assertEqual(self.submit('Ndoda 2kg sugar under $5 in Bindura',scenario='gateway_offline',id=id)['status'],'delivered')
 def test_handset_failure_does_not_repeat_order(self):
  self.send('Ndoda 2kg sugar under $5 in Bindura');self.send('1');x=self.send('YES',scenario='handset_offline');self.assertEqual(x['status'],'delivery_pending');self.assertIsNone(x['reply']);self.assertEqual(len(self.c.get('/api/orders').json()),1)
  x=self.action(x['id'],'restore');self.assertIn('UNPAID',x['reply']);self.action(x['id'],'restore');self.assertEqual(len(self.c.get('/api/orders').json()),1)
 def test_subscriber_isolation(self):
  self.send('Ndoda 2kg sugar under $5 in Bindura');self.send('1');self.assertIn('No matching',self.send('YES',subscriber='bob')['reply']);self.assertEqual(len(self.c.get('/api/orders').json()),0);self.assertIn('UNPAID',self.send('YES')['reply'])
 def test_virtual_knowledge(self):
  r=Mock();r.json.return_value={'model':'mock','choices':[{'message':{'content':'Plants use sunlight to make food.'},'finish_reason':'stop'}]}
  with patch.dict(os.environ,{'CAIMEX_ENABLED':'1','CAIMEX_API_KEY':'mock'}),patch('tengai.intelligence.httpx.post',return_value=r) as p:
   x=self.send('Explain photosynthesis',mode='ask');self.assertIn('Plants',x['reply']);self.assertEqual(x['trace']['caimex'],'ok');self.assertEqual(p.call_count,1)
 def test_stop_suppresses_reply(self):
  self.send('STOP');x=self.send('hello');self.assertEqual(x['status'],'suppressed');self.assertIsNone(x['reply']);self.assertEqual(x['outbound']['segments'],0)
 def test_bad_destination_and_segments(self):
  r=self.c.post('/api/network/submit',json={'message_id':'bad-destination','subscriber':'alice','message':'hello','destination':'+263123456789'});self.assertEqual(r.status_code,422)
  self.assertEqual(segments('a'*160)['segments'],1);self.assertEqual(segments('a'*161)['segments'],2);self.assertEqual(segments('^'*81)['segments'],2);self.assertEqual(segments('界'*71)['segments'],2)
 def test_operator_auth(self):
  with patch.dict(os.environ,{'ADMIN_TOKEN':'fake-token'}):
   self.assertEqual(self.c.get('/api/network').status_code,401);self.assertEqual(self.c.get('/api/network',headers={'Authorization':'Bearer fake-token'}).status_code,200)
 def test_retailer_order_feed(self):
  self.send('Ndoda 2kg sugar under $5 in Bindura');self.send('1');self.send('YES');v=self.c.get('/api/network/retailers').json();self.assertTrue(v['simulated']);a=next(x for x in v['retailers'] if x['name']=='Demo Market A');b=next(x for x in v['retailers'] if x['name']=='Demo Market B');self.assertEqual(a['orders'],1);self.assertEqual(b['orders'],0);o=self.c.get('/api/network/retailers/'+a['id']+'/orders').json();self.assertEqual(o['orders'][0]['cents'],360);self.assertEqual(o['orders'][0]['status'],'demo_unpaid');self.assertNotIn('customer',o['orders'][0]);self.assertEqual(self.c.get('/api/network/retailers/'+b['id']+'/orders').json()['orders'],[])
