import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock, patch
if 'tengai.app' not in __import__('sys').modules:
    os.environ['TENGAI_DB'] = str(Path(tempfile.mkdtemp())/'semantic_bootstrap.sqlite3')
from tengai.app import handle, db, init

class SemanticTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        p=patch('tengai.app.DB',Path(folder.name)/'semantic.sqlite3'); p.start(); self.addCleanup(p.stop)
        init()
        p=patch.dict(os.environ, {'CAIMEX_ENABLED':'1','CAIMEX_API_KEY':'fake'}); p.start(); self.addCleanup(p.stop)
        p=patch('tengai.app.predictor.predict',return_value={'intent':'sell','confidence':.9711,'entities':{'location':['bindura']},'latency_ms':7.53,'source':'Neni V1'}); p.start(); self.addCleanup(p.stop)
        self.provider=Mock(); self.set_provider()
        p=patch('tengai.app.httpx.post',return_value=self.provider); self.post=p.start(); self.addCleanup(p.stop)
    def set_provider(self, candidate='sugar', product=None):
        self.provider.json.return_value={'choices':[{'message':{'content':json.dumps({'intent':'buy','product':product,'suggested_product':candidate})}}]}
    def send(self,text,customer='semantic',channel='demo'):
        return handle(channel+':'+customer,text,channel)
    def test_caimex_corrects_and_suggests(self):
        x=self.send('Please find sweetener in Bindura')
        self.assertEqual(x['trace']['intent'],'sell'); self.assertEqual(x['trace']['effective_intent'],'buy'); self.assertIsNone(x['trace']['fields']['product']); self.assertEqual(x['trace']['recommendation']['method'],'caimex'); self.assertIn('Would sugar suit you?',x['reply']); self.assertIn('$1.80',x['reply'])
        self.assertIn('No matching',self.send('YES')['reply']); self.assertIn('Reply YES',self.send('1')['reply']); self.assertIn('UNPAID',self.send('YES')['reply']); self.send('YES')
        with db() as c: self.assertEqual(c.execute('SELECT qty,cents FROM orders').fetchall()[0][:],(1,180)); self.assertEqual(c.execute('SELECT count(*) FROM orders').fetchone()[0],1)
    def test_null_response_fallback(self):
        self.set_provider(None); x=self.send('Please find sweetener in Bindura'); self.assertEqual(x['trace']['recommendation']['method'],'local_category_rule'); self.assertIn('Would sugar suit you?',x['reply'])
    def test_opt_out_and_dismiss(self):
        self.assertIn('Would sugar',self.send('Please find sweetener in Bindura')['reply']); self.assertIn('dismissed',self.send('NO')['reply']); self.assertIn('No matching',self.send('1')['reply']); self.send('NO SUGGESTIONS'); x=self.send('Please find sweetener in Bindura'); self.assertEqual(x['reply'],'Which product?'); self.assertEqual(x['trace']['recommendation']['status'],'disabled')
    def test_budget_stock_and_town(self):
        self.assertEqual(self.send('Please find 2kg sweetener under $1 in Bindura','budget')['reply'],'Which product?'); self.assertEqual(self.send('Please find sweetener','town')['reply'],'Which product?')
        with db() as c: c.execute("UPDATE products SET stock=0 WHERE location='Bindura' AND name='sugar'")
        self.assertEqual(self.send('Please find sweetener in Bindura','stock')['reply'],'Which product?')
    def test_invalid_and_exclusion(self):
        self.set_provider('invented item'); x=self.send('Please find sweetener in Bindura','invalid'); self.assertEqual(x['trace']['caimex'],'invalid_output'); self.assertNotIn('Would sugar',x['reply'])
        self.set_provider(); x=self.send('Please find diabetic sweetener in Bindura','exclude'); self.assertNotIn('Would sugar',x['reply'])
    def test_real_sms_no_external(self):
        x=self.send('Please find sweetener in Bindura','smsuser','sms'); self.assertEqual(x['trace']['caimex'],'local_only'); self.post.assert_not_called()
