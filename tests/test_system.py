import os,tempfile,unittest,json,time,hmac,hashlib
from pathlib import Path
from unittest.mock import patch,Mock
os.environ['TENGAI_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
from fastapi.testclient import TestClient
from tengai.app import app,verify,db,predictor
class System(unittest.TestCase):
 def setUp(self): self.c=TestClient(app)
 def send(self,msg,customer='buyer'): return self.c.post('/api/demo',json={'customer':customer,'message':msg}).json()
 def test_01_model(self):
  p=predictor.predict('ndoda 2kg sugar under $5 in Bindura'); self.assertEqual(p['intent'],'buy'); self.assertIn('sugar',p['entities']['product']); self.assertLess(p['latency_ms'],1000)
 def test_02_purchase(self):
  x=self.send('Ndoda 2kg yeshuga under $5 in Bindura'); self.assertIn('$3.60',x['reply']); self.assertIn('Reply YES',self.send('1')['reply']); self.assertEqual(len(self.c.get('/api/orders').json()),0); self.assertIn('UNPAID',self.send('YES')['reply']); self.send('YES'); self.assertEqual(len(self.c.get('/api/orders').json()),1); self.assertIn('demo_unpaid',self.send('track order')['reply'])
 def test_03_budget_and_isolation(self):
  self.assertIn('No demo stock',self.send('Ndoda 2kg sugar under $1 in Bindura','poor')['reply']); self.assertIn('No matching',self.send('YES','other')['reply']); self.assertIn('No orders',self.send('track order','other')['reply'])
 def test_04_context(self):
  self.assertIn('Which town',self.send('ndoda sugar','ctx')['reply']); self.assertIn('Demo Market',self.send('Bindura','ctx')['reply']); self.send('1','ctx'); self.assertIn('cancelled',self.send('NO','ctx')['reply'])
 def test_05_sell_stop(self):
  self.assertIn('seller request',self.send('ndine 20 huku dzekutengesa mu Bindura','seller')['reply']); self.assertIn('saved',self.send('YES','seller')['reply']); self.send('STOP','seller'); self.assertEqual(self.send('hello','seller')['reply'],''); self.assertIn('TENGAI demo',self.send('START','seller')['reply'])
 def test_06_webhook(self):
  raw=json.dumps({'webhookEvent':'MESSAGE_RECEIVED','smsId':'fake-123','sender':'+263770000001','deviceId':'demo-device','message':'ndoda sugar in Bindura'}).encode(); t=str(int(time.time())); secret='fictional-test-secret-123'; sig=hmac.new(secret.encode(),t.encode()+b'.'+raw,hashlib.sha256).hexdigest(); hdr={'x-textbee-signature':f't={t},v1={sig}'}; env={'TEXTBEE_WEBHOOK_SECRET':secret,'ADMIN_TOKEN':'test-admin','TEXTBEE_API_KEY':'fake','TEXTBEE_DEVICE_ID':'demo-device','SMS_TEST_ALLOWLIST':'+263770000001'}
  response=Mock(); response.json.return_value={'data':{'smsBatchId':'mock-batch'}}
  with patch.dict(os.environ,env),patch('tengai.app.httpx.post',return_value=response) as post:
   self.assertEqual(self.c.post('/webhooks/textbee',content=raw).status_code,401); self.assertEqual(self.c.get('/api/products').status_code,401); self.assertTrue(self.c.post('/webhooks/textbee',content=raw,headers=hdr).json()['accepted']); self.assertTrue(self.c.post('/webhooks/textbee',content=raw,headers=hdr).json()['duplicate']); self.assertEqual(post.call_count,1)
   a=self.c.get('/api/activity',headers={'Authorization':'Bearer test-admin'}).json(); self.assertEqual(a['sms'][0]['status'],'accepted_not_delivered')
 def test_07_caimex_mock(self):
  response=Mock(); response.json.return_value={'choices':[{'message':{'content':'{"intent":"buy","product":"sugar"}'}}]}
  with patch.dict(os.environ,{'CAIMEX_ENABLED':'1','CAIMEX_API_KEY':'fake'}),patch('tengai.app.httpx.post',return_value=response) as post,patch('tengai.app.predictor.predict',return_value={'intent':'unknown','confidence':.3,'entities':{},'source':'Neni V1','latency_ms':1}):
   x=self.send('please find sweetener in Bindura','fallback'); self.assertEqual(x['trace']['caimex'],'ok'); self.assertIn('Demo Market',x['reply']); self.assertEqual(post.call_count,1)
 def test_08_ui(self): self.assertIn('TENGAI',self.c.get('/').text); self.assertEqual(self.c.get('/health').status_code,200)
if __name__=='__main__': unittest.main()
