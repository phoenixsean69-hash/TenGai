import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock, patch
import httpx
if 'tengai.app' not in __import__('sys').modules:
    os.environ['TENGAI_DB']=str(Path(tempfile.mkdtemp())/'recovery_bootstrap.sqlite3')
from tengai.app import handle, db, init

class CaimexRecoveryTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        for p in (patch('tengai.app.DB',Path(d.name)/'test.sqlite3'),patch.dict(os.environ,{'CAIMEX_ENABLED':'1','CAIMEX_API_KEY':'fake','CAIMEX_JSON_MODE':'0'}),patch('tengai.app.predictor.predict',return_value={'intent':'sell','confidence':.9711,'entities':{'location':['bindura']},'latency_ms':8.17,'source':'Neni V1'})):
            p.start(); self.addCleanup(p.stop)
        init()
    def send(self,text='Please find sweetener in Bindura'):
        return handle('demo:recovery',text)
    def check_no_listing(self):
        self.assertIn('No matching',self.send('YES')['reply'])
        with db() as c: self.assertEqual(c.execute('SELECT count(*) FROM listings').fetchone()[0],0)
    def test_http_failure(self):
        response=httpx.Response(429,request=httpx.Request('POST','https://api.caimex.ai/v1/chat/completions'))
        with patch('tengai.app.httpx.post',return_value=response):
            x=self.send(); self.assertEqual(x['trace']['caimex'],'http_429'); self.assertEqual(x['trace']['effective_intent'],'buy'); self.assertEqual(x['trace']['recommendation']['method'],'local_category_rule'); self.assertIn('Would sugar',x['reply']); self.check_no_listing()
    def test_timeout(self):
        with patch('tengai.app.httpx.post',side_effect=httpx.ReadTimeout('private details')):
            x=self.send(); self.assertEqual(x['trace']['caimex'],'timeout'); self.assertNotIn('private details',str(x)); self.assertIn('Would sugar',x['reply']); self.check_no_listing()
    def test_fenced_json(self):
        r=Mock(); r.json.return_value={'choices':[{'message':{'content':'```json\n'+json.dumps({'intent':'buy','product':None,'suggested_product':'sugar'})+'\n```'}}]}
        with patch('tengai.app.httpx.post',return_value=r) as post:
            x=self.send(); self.assertEqual(x['trace']['caimex'],'ok'); self.assertEqual(x['trace']['recommendation']['method'],'caimex'); self.assertNotIn('response_format',post.call_args.kwargs['json']); self.assertEqual(post.call_args.kwargs['json']['max_tokens'],512)
    def test_truncated_output(self):
        r=Mock(); r.json.return_value={'choices':[{'finish_reason':'length','message':{'content':'{"intent":'}}]}
        with patch('tengai.app.httpx.post',return_value=r):
            x=self.send(); self.assertEqual(x['trace']['caimex'],'truncated_output'); self.assertIn('Would sugar',x['reply'])
    def test_ambiguous_request_no_seller(self):
        with patch('tengai.app.httpx.post',side_effect=httpx.ReadTimeout('timeout')):
            x=self.send('Something in Bindura'); self.assertEqual(x['trace']['effective_intent'],'unknown'); self.assertIn('buy or sell',x['reply']); self.check_no_listing()
    def test_explicit_buy_known_product(self):
        with patch('tengai.app.httpx.post',side_effect=httpx.ReadTimeout('timeout')):
            x=self.send('Please find sugar in Bindura'); self.assertEqual(x['trace']['effective_intent'],'buy'); self.assertIn('Demo Market',x['reply'])
