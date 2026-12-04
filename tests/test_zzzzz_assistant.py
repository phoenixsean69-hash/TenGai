import os, json, unittest, tempfile
from pathlib import Path
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
if 'tengai.app' not in __import__('sys').modules: os.environ['TENGAI_DB']=str(Path(tempfile.mkdtemp())/'assistant.sqlite3')
from tengai.app import app,db,init
from tengai import intelligence as ai

def response(content):
 r=Mock();r.json.return_value={'model':'mock-provider','choices':[{'message':{'content':content},'finish_reason':'stop'}]};return r
class AssistantTests(unittest.TestCase):
 def setUp(self):
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
  for p in [patch('tengai.app.DB',Path(d.name)/'db.sqlite3'),patch.dict(os.environ,{'CAIMEX_ENABLED':'1','CAIMEX_API_KEY':'mock'})]:p.start();self.addCleanup(p.stop)
  ai.MEM.clear();init();self.c=TestClient(app)
 def send(self,text,mode='auto',customer='test'):return self.c.post('/api/assistant',json={'customer':customer,'message':text,'mode':mode}).json()
 def test_education(self):
  with patch('tengai.intelligence.httpx.post',side_effect=[response('{"route":"education"}'),response('Plants use sunlight, water and carbon dioxide to make sugar and release oxygen.')]) as p:
   x=self.send('Explain photosynthesis');self.assertEqual(x['trace']['effective_intent'],'education');self.assertEqual(x['trace']['caimex'],'ok');self.assertIn('Plants',x['reply']);self.assertEqual(p.call_count,2);self.assertIn('Teach the concept',p.call_args.kwargs['json']['messages'][0]['content'])
  self.assertEqual(self.c.get('/api/orders').json(),[])
 def test_language_followup_and_isolation(self):
  with patch('tengai.intelligence.httpx.post',side_effect=[response('Plants use light.'),response('Chiedza chinoshandiswa nezvirimwa.'),response('Hello.')]) as p:
   self.send('Explain photosynthesis','ask');self.send('Explain in Shona','ask');self.assertIn('Plants use light.',str(p.call_args.kwargs['json']['messages']));self.send('Hello','ask','other');self.assertNotIn('Plants use light.',str(p.call_args.kwargs['json']['messages']))
 def test_shop_and_no_external_for_routine(self):
  with patch('tengai.intelligence.httpx.post') as post:
   self.assertIn('$3.60',self.send('Ndoda 2kg yeshuga under $5 in Bindura','shop')['reply']);self.assertIn('Reply YES',self.send('1','shop')['reply']);self.assertIn('UNPAID',self.send('YES','shop')['reply']);post.assert_not_called()
 def test_ask_clears_checkout_and_no_payment(self):
  self.send('Ndoda 2kg sugar under $5 in Bindura','shop');self.send('1','shop')
  with patch('tengai.intelligence.httpx.post',return_value=response('This is an explanation.')):self.send('YES','ask')
  self.assertIn('No matching',self.send('YES','shop')['reply']);self.assertEqual(self.c.get('/api/orders').json(),[])
 def test_privacy_and_stop(self):
  with patch('tengai.intelligence.httpx.post') as p:
   self.assertEqual(self.send('my OTP is 123456','ask')['trace']['caimex'],'blocked_sensitive');self.send('STOP','ask');self.assertEqual(self.send('Tell me a joke','ask')['reply'],'');p.assert_not_called()
 def test_invalid_router(self):
  with patch('tengai.intelligence.httpx.post',return_value=response('{"route":"execute_payment"}')):
   x=self.send('Explain photosynthesis');self.assertEqual(x['trace']['router_status'],'invalid_output');self.assertIn('unavailable',x['reply'])
 def test_prompt_lab(self):
  x=self.c.get('/api/lab/prompts').json();self.assertEqual(set(x['profiles']),{'general','education','agriculture','translation'});self.assertIn('Prompt studio',self.c.get('/').text)
 def test_long_output(self):
  with patch('tengai.intelligence.httpx.post',return_value=response('a'*301)):
   x=self.send('Tell me about maize','ask');self.assertEqual(x['trace']['caimex'],'too_long');self.assertIn('unavailable',x['reply'])
