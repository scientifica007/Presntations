import copy, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from operations import compile_deck
from contract import parse,ContractError
P=ROOT/'examples/operations-v3.json'
class OperationTests(unittest.TestCase):
 def setUp(self):self.raw=parse(P)
 def reject(self,edit,code):
  d=copy.deepcopy(self.raw);edit(d)
  with self.assertRaises(ContractError) as e:compile_deck(d,P)
  self.assertEqual(e.exception.code,code)
 def test_compiles_clean(self):
  d,w=compile_deck(self.raw,P);self.assertEqual(w,[]);self.assertEqual(d['schema'],3);self.assertEqual([len(s['cues']) for s in d['shots']],[2,5,4,2])
 def test_deterministic(self):self.assertEqual(compile_deck(self.raw,P),compile_deck(self.raw,P))
 def test_input_unchanged(self):
  old=copy.deepcopy(self.raw);compile_deck(self.raw,P);self.assertEqual(old,self.raw)
 def test_decomposition(self):
  d,_=compile_deck(self.raw,P);self.assertEqual([c['show'] for c in d['shots'][1]['cues']],[['whole'],['whole'],['whole','goal'],['whole','goal','activity'],['whole','goal','activity','evidence']])
 def test_composition(self):
  d,_=compile_deck(self.raw,P);self.assertEqual([c['show'] for c in d['shots'][2]['cues']],[['goal','activity','evidence'],['goal','activity','evidence'],['goal','activity','evidence','whole'],['whole']])
 def test_conflict(self):self.reject(lambda d:d['shots'][1].update(cues=[]),'OP_CONFLICT')
 def test_kind(self):self.reject(lambda d:d['shots'][1]['operation'].update(kind='unknown'),'OP_KIND')
 def test_part_count(self):self.reject(lambda d:d['shots'][1]['operation'].update(parts=[]),'TYPE')
 def test_one_part(self):self.reject(lambda d:d['shots'][1]['operation'].update(parts=d['shots'][1]['operation']['parts'][:1]),'OP_PARTS')
 def test_duplicate(self):self.reject(lambda d:d['shots'][1]['operation']['parts'][0].update(id='whole'),'DUPLICATE_ID')
 def test_spacing(self):self.reject(lambda d:d['shots'][1]['operation'].update(spacing=500),'RANGE')
 def test_start(self):self.reject(lambda d:d['shots'][1]['operation'].update(start='all'),'OP_START')
 def test_first_shot_link(self):self.reject(lambda d:d['shots'][0].update(continuity=[{'from':'a','to':'b'}]),'CONTINUITY')
 def test_missing_link(self):self.reject(lambda d:d['shots'][1]['continuity'][0].update(to='missing'),'CONTINUITY')
 def test_duplicate_link(self):self.reject(lambda d:d['shots'][1]['continuity'].append({'from':'concept','to':'whole'}),'CONTINUITY')
 def test_invisible_link(self):self.reject(lambda d:d['shots'][1]['continuity'][0].update(to='goal'),'CONTINUITY')
 def test_different_identity(self):self.reject(lambda d:d['shots'][0]['elements'][1].update(text='اختلاف'),'CONTINUITY')
 def test_different_color(self):self.reject(lambda d:d['shots'][0]['elements'][1].update(color='warm'),'CONTINUITY')
 def test_invalid_size(self):self.reject(lambda d:d['shots'][1]['operation']['whole'].update(size='large'),'RANGE')
 def test_sequential_composition(self):
  self.raw['shots'][2].pop('continuity');self.raw['shots'][2]['operation'].pop('start');d,_=compile_deck(self.raw,P);self.assertEqual(d['shots'][2]['cues'][0]['show'],['goal'])
if __name__=='__main__':unittest.main(verbosity=2)
