import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from operations import compile_deck
from contract import parse,ContractError
P=ROOT/'examples/network-v3.json'
class NetworkTest(unittest.TestCase):
 def setUp(self):self.raw=parse(P)
 def compiled(self):return compile_deck(self.raw,P)[0]
 def reject(self,fn,code):
  fn(self.raw)
  with self.assertRaises(ContractError) as cm:self.compiled()
  self.assertEqual(cm.exception.code,code)
 def test_sequence(self):
  s=self.compiled()['shots'][1];first={}
  for i,c in enumerate(s['cues']):
   for k in c['show']:first.setdefault(k,i)
  for e in s['elements']:
   if 'relation' not in e:continue
   r=e['relation'];self.assertLess(first[r['from']],first[e['id']]);self.assertTrue(first[r['to']]<first[e['id']] if r['feedback'] else first[e['id']]<first[r['to']]);self.assertIn('route',e)
 def test_emphasis(self):
  c=self.compiled()['shots'][1]['cues'];marked=[i for i,v in enumerate(c) if 'emphasis' in v];self.assertEqual(len(marked),4)
  for i in marked:self.assertEqual(c[i]['show'],c[i-1]['show'])
  self.assertNotIn('emphasis',c[-1]);self.assertEqual(c[-1]['show'],c[-2]['show'])
 def test_empty_emphasis(self):self.reject(lambda d:d['shots'][1]['operation']['emphasis'].append({}),'TYPE')
 def test_bad_target(self):self.reject(lambda d:d['shots'][1]['operation']['emphasis'][0]['targets'].append('absent'),'EMPHASIS_TARGET')
 def test_duplicate_target(self):self.reject(lambda d:d['shots'][1]['operation']['emphasis'][0]['targets'].append('goal'),'EMPHASIS_TARGET')
 def test_bad_mode(self):self.reject(lambda d:d['shots'][1]['operation']['emphasis'][0].update(mode='flash'),'EMPHASIS_MODE')
 def test_missing_reason(self):self.reject(lambda d:d['shots'][1]['operation']['emphasis'][0].update(reason=''),'TYPE')
 def test_cycle(self):self.reject(lambda d:d['shots'][1]['operation']['edges'][-1].update(feedback=False),'NETWORK_CYCLE')
 def test_unknown_endpoint(self):self.reject(lambda d:d['shots'][1]['operation']['edges'][0].update(to='unknown'),'NETWORK_ENDPOINT')
 def test_route_intersection(self):self.reject(lambda d:d['shots'][1]['operation']['edges'][0].update(via=[[320,400]]),'NETWORK_ROUTE')
 def test_bad_waypoint(self):self.reject(lambda d:d['shots'][1]['operation']['edges'][0].update(via=[[2000,400]]),'RANGE')
 def test_duplicate_node(self):self.reject(lambda d:d['shots'][1]['operation']['nodes'][1].update(id='goal'),'DUPLICATE_ID')
 def test_early_emphasis(self):self.reject(lambda d:d['shots'][2]['cues'][0].update(emphasis={'mode':'focus','targets':['a'],'reason':'test'}),'EMPHASIS_TARGET')
 def test_reveal_and_emphasis(self):self.reject(lambda d:d['shots'][2]['cues'][1].update(emphasis={'mode':'focus','targets':['b'],'reason':'test'}),'EMPHASIS_TARGET')
 def test_determinism(self):self.assertEqual(self.compiled(),self.compiled())
if __name__=='__main__':unittest.main(verbosity=2)
