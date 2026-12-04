import unittest,os,tempfile
from pathlib import Path
from unittest.mock import patch
if 'tengai.app' not in __import__('sys').modules:
 os.environ['TENGAI_DB']=str(Path(tempfile.mkdtemp())/'lab.sqlite3')
from tengai.app import app,predictor,db
from fastapi.testclient import TestClient
class ModelLabTests(unittest.TestCase):
 def setUp(self): self.c=TestClient(app)
 def test_common_benchmark(self):
  m=self.c.get('/api/lab/compare').json(); self.assertEqual(m['test_examples'],357); self.assertGreater(m['intent_macro_f1'],m['old_model_same_test']['intent_macro_f1']); self.assertGreater(m['char_tfidf_baseline_same_test']['intent_macro_f1'],m['intent_macro_f1'])
 def test_raw_comparison_no_external_calls(self):
  with db() as c: before=c.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
  with patch('tengai.app.httpx.post') as post:
   x=self.c.post('/api/lab/compare',json={'customer':'lab_test','message':'Please find sweetener in Bindura'}).json();post.assert_not_called()
  self.assertEqual(x['active']['intent'],'sell'); self.assertEqual(x['candidate']['intent'],'buy');self.assertIn('sweetener',x['candidate']['entities']['product']);self.assertNotEqual(x['candidate']['temperature'],1)
  with db() as c: self.assertEqual(c.execute('SELECT COUNT(*) FROM orders').fetchone()[0],before)
 def test_active_unchanged(self):
  self.assertEqual(predictor.temperature,1); self.assertEqual(predictor.predict('ndoda sugar')['intent'],'buy'); self.assertIn('Model comparison',self.c.get('/').text)
