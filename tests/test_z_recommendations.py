import unittest, tempfile, os
from pathlib import Path
from unittest.mock import patch
if 'tengai.app' not in __import__('sys').modules:
 os.environ['TENGAI_DB']=str(Path(tempfile.mkdtemp())/'recommendation_bootstrap.sqlite3')
from tengai.app import handle,db,init

class RecommendationTests(unittest.TestCase):
 def send(self,msg,customer='reco'):
  # Isolate recommendation logic from the known weak model generalisation.
  with patch('tengai.app.predictor.predict',return_value={'intent':'buy','confidence':.99,'entities':{},'latency_ms':1,'source':'mock Neni'}):
   return handle('demo:'+customer,msg)
 def setUp(self):
  folder=tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
  patcher=patch('tengai.app.DB',Path(folder.name)/'recommendations.sqlite3'); patcher.start(); self.addCleanup(patcher.stop)
  init()
  with db() as c:
   for t in ('sessions','preferences','orders','products'): c.execute('DELETE FROM '+t)
   c.executemany('INSERT INTO products(name,merchant,location,unit,cents,stock) VALUES(?,?,?,?,?,?)',[('sugar','Test A','Bindura','kg',180,40),('sugar','Test B','Harare','kg',100,40)])
 def test_smaller_and_explicit_confirmation(self):
  x=self.send('Ndoda 2kg sugar under $2 in Bindura'); self.assertIn('1 kg sugar',x['reply']); self.assertEqual(x['trace']['recommendation']['total_cents'],180)
  self.assertIn('No matching',self.send('YES')['reply']); self.assertIn('Reply YES',self.send('1')['reply']); self.assertIn('UNPAID',self.send('YES')['reply']); self.send('YES')
  with db() as c:
   self.assertEqual(c.execute('SELECT qty,cents FROM orders').fetchone()[:],(1,180)); self.assertEqual(c.execute("SELECT stock FROM products WHERE merchant='Test A'").fetchone()[0],39)
 def test_no_affordable_alternative(self):
  x=self.send('Ndoda 2kg sugar under $1 in Bindura'); self.assertIn('No affordable',x['reply']); self.assertNotIn('Reply 1',x['reply']); self.assertEqual(x['trace']['recommendation']['status'],'none')
 def test_optout_persistent_and_isolated(self):
  self.send('NO SUGGESTIONS'); self.send('RESET'); x=self.send('Ndoda 2kg sugar under $2 in Bindura'); self.assertIn('Suggestions off',x['reply']); self.assertEqual(x['trace']['recommendation']['status'],'disabled'); self.assertIn('Smaller quantity',self.send('Ndoda 2kg sugar under $2 in Bindura','other')['reply']); self.send('SUGGESTIONS ON'); self.assertIn('Smaller quantity',self.send('Ndoda 2kg sugar under $2 in Bindura')['reply'])
 def test_dismiss(self):
  self.send('Ndoda 2kg sugar under $2 in Bindura'); self.assertIn('dismissed',self.send('NO')['reply']); self.assertIn('No matching',self.send('1')['reply'])
 def test_other_town(self):
  x=self.send('Ndoda 2kg sugar under $2 in Mutare'); self.assertIn('Different town',x['reply']); self.assertIn('Harare',x['reply']); self.assertEqual(x['trace']['recommendation']['kind'],'other_town')
 def test_stale_offer(self):
  self.send('Ndoda 2kg sugar under $2 in Bindura');
  with db() as c: c.execute("UPDATE products SET cents=200 WHERE merchant='Test A'")
  self.assertIn('changed',self.send('1')['reply']); self.assertIn('No matching',self.send('YES')['reply'])
