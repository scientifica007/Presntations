import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from operations import compile_deck
from contract import parse,ContractError
P=ROOT/'examples/branch-v3.json'
class Navigation(unittest.TestCase):
 def setUp(self):self.d=parse(P)
 def compile(self):return compile_deck(self.d,P)[0]
 def reject(self,fn,code):
  fn(self.d)
  with self.assertRaises(ContractError) as c:self.compile()
  self.assertEqual(c.exception.code,code)
 def test_valid(self):self.assertEqual(len(self.compile()['navigation']['question']),2)
 def test_determinism(self):self.assertEqual(self.compile(),self.compile())
 def test_missing_target(self):self.reject(lambda d:d['navigation']['routes'][0]['choices'][0].update(to='missing'),'NAV_TARGET')
 def test_back_edge(self):self.reject(lambda d:d['navigation']['routes'][1]['choices'][0].update(to='question'),'NAV_TARGET')
 def test_self_edge(self):self.reject(lambda d:d['navigation']['routes'][0]['choices'][0].update(to='question'),'NAV_TARGET')
 def test_duplicate_target(self):self.reject(lambda d:d['navigation']['routes'][0]['choices'][0].update(to='detail'),'NAV_DUPLICATE')
 def test_duplicate_label(self):self.reject(lambda d:d['navigation']['routes'][0]['choices'][0].update(label='تحليل تفصيلي'),'NAV_DUPLICATE')
 def test_source(self):self.reject(lambda d:d['navigation']['routes'][0].update({'from':'join'}),'NAV_SOURCE')
 def test_duplicate_source(self):self.reject(lambda d:d['navigation']['routes'].append(copy.deepcopy(d['navigation']['routes'][0])),'NAV_SOURCE')
 def test_unreachable(self):self.reject(lambda d:d['navigation']['routes'][0]['choices'][0].update(to='join'),'NAV_UNREACHABLE')
 def test_no_fork(self):self.reject(lambda d:d['navigation'].update(routes=[{'from':'question','choices':[{'label':'next','to':'short'}]}]),'NAV_FORK')
 def test_unknown_field(self):self.reject(lambda d:d['navigation'].update(extra=1),'UNKNOWN_FIELD')
 def test_null(self):self.reject(lambda d:d.update(navigation=None),'TYPE')
 def test_legacy_unchanged(self):
  for p in (ROOT/'examples').glob('*.json'):
   if p!=P:self.assertNotIn('navigation',compile_deck(parse(p),p)[0])
if __name__=='__main__':unittest.main(verbosity=2)
