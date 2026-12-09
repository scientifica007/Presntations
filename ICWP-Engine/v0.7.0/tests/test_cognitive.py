import sys,copy,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from contract import parse,ContractError
from operations import compile_deck
P=ROOT/'examples/cognitive-v3.json'
class CognitiveTests(unittest.TestCase):
 def setUp(self):self.raw=parse(P)
 def compile(self):return compile_deck(self.raw,P)[0]
 def reject(self,i,edit,code):
  edit(self.raw['shots'][i]['operation'])
  with self.assertRaises(ContractError) as e:self.compile()
  self.assertEqual(e.exception.code,code)
 def test_clean(self):
  d,w=compile_deck(self.raw,P);self.assertEqual(w,[]);self.assertEqual([len(s['cues']) for s in d['shots']],[1,9,1,11,1,9])
 def test_deterministic(self):self.assertEqual(self.compile(),self.compile())
 def test_unchanged(self):
  a=copy.deepcopy(self.raw);self.compile();self.assertEqual(a,self.raw)
 def test_compare(self):
  c=self.compile()['shots'][1]['cues'];self.assertEqual(c[0]['show'],['basis']);self.assertEqual(c[2]['show'],['basis','a','b']);self.assertEqual(c[3]['show'][-1],'dim')
 def test_classify(self):
  c=self.compile()['shots'][3]['cues'];self.assertEqual(c[0]['show'],['criterion']);self.assertEqual(c[-1]['move']['i1']['box'][:2],[850,365]);self.assertEqual(c[-1]['move']['i4']['box'][:2],[100,520]);self.assertEqual(len(c[-1]['move']),4)
 def test_generalize(self):
  c=self.compile()['shots'][5]['cues'];self.assertEqual(c[0]['show'],['q']);self.assertEqual(c[-2]['show'],['q','s1','s2','s3']);self.assertEqual(c[-1]['show'],['s1','s2','s3','f'])
 def test_compare_count(self):self.reject(1,lambda o:o['alternatives'].pop(),'OP_COUNT')
 def test_compare_values(self):self.reject(1,lambda o:o['dimensions'][0]['values'].pop(),'OP_COUNT')
 def test_compare_dimensions(self):self.reject(1,lambda o:o['dimensions'].append(o['dimensions'][0]),'OP_COUNT')
 def test_duplicate(self):self.reject(1,lambda o:o['alternatives'][0].update(id='basis'),'DUPLICATE_ID')
 def test_unknown_group(self):self.reject(3,lambda o:o['items'][0].update(group='unknown'),'OP_GROUP')
 def test_overfilled_group(self):self.reject(3,lambda o:o['items'][1].update(group='g1'),'OP_COUNT')
 def test_group_count(self):self.reject(3,lambda o:o['groups'].pop(),'OP_COUNT')
 def test_shared_count(self):self.reject(5,lambda o:o['shared'].append(o['shared'][0]),'OP_COUNT')
 def test_basis_required(self):self.reject(5,lambda o:o.pop('basis_note'),'REQUIRED')
 def test_basis_empty(self):self.reject(5,lambda o:o.update(basis_note=''),'TYPE')
if __name__=='__main__':unittest.main(verbosity=2)
