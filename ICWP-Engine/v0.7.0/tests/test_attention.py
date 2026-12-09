import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from operations import compile_deck
from contract import parse,ContractError
P=ROOT/'examples/attention-v3.json'
class AttentionTest(unittest.TestCase):
 def setUp(self):self.raw=parse(P)
 def compile(self):return compile_deck(self.raw,P)[0]
 def reject(self,fn,code):
  fn(self.raw)
  with self.assertRaises(ContractError) as cm:self.compile()
  self.assertEqual(cm.exception.code,code)
 def test_modes(self):
  d=self.compile();m=[c['emphasis']['mode'] for s in d['shots'] for c in s['cues'] if 'emphasis' in c]
  for mode in ['spotlight','path','zoom','reset']:self.assertIn(mode,m)
 def test_visibility(self):
  for s in self.compile()['shots']:
   for i,c in enumerate(s['cues']):
    if c.get('emphasis'):self.assertEqual(c['show'],s['cues'][i-1]['show'])
 def test_region(self):
  c=next(c for c in self.compile()['shots'][1]['cues'] if c.get('emphasis',{}).get('mode')=='spotlight');self.assertEqual(c['emphasis']['region'],[1012,327,536,166])
 def test_path(self):self.reject(lambda d:d['shots'][1]['operation']['emphasis'][5].update(targets=['goal','gc','activity','ae','evidence']),'ATTENTION_PATH')
 def test_reverse_path(self):self.reject(lambda d:d['shots'][1]['operation']['emphasis'][5].update(targets=['evidence','ae','activity']),'ATTENTION_PATH')
 def test_short_path(self):self.reject(lambda d:d['shots'][1]['operation']['emphasis'][5].update(targets=['goal']),'ATTENTION_PATH')
 def test_zoom_range(self):self.reject(lambda d:d['shots'][2]['cues'][2]['emphasis'].update(factor=2),'RANGE')
 def test_zoom_outside(self):self.reject(lambda d:d['shots'][2]['elements'][0].update(box=[0,300,900,170]),'ATTENTION_ZOOM')
 def test_zoom_overlap(self):self.reject(lambda d:d['shots'][2]['elements'][1].update(box=[200,480,1200,100]),'ATTENTION_ZOOM')
 def test_zoom_multiple(self):self.reject(lambda d:d['shots'][2]['cues'][2]['emphasis'].update(targets=['main','context']),'ATTENTION_ZOOM')
 def test_missing_factor(self):self.reject(lambda d:d['shots'][2]['cues'][2]['emphasis'].pop('factor'),'ATTENTION_ZOOM')
 def test_wrong_factor(self):self.reject(lambda d:d['shots'][1]['operation']['emphasis'][4].update(factor=1.2),'ATTENTION_ZOOM')
 def test_reset_without_emphasis(self):self.reject(lambda d:d['shots'][2]['cues'][2].pop('emphasis'),'ATTENTION_RESET')
 def test_reset_target(self):self.reject(lambda d:d['shots'][2]['cues'][3]['emphasis'].update(targets=['main']),'ATTENTION_RESET')
 def test_geometry(self):self.reject(lambda d:d['shots'][2]['cues'][2].update(move={'main':{'box':[350,310,900,170]}},motion_reason='test'),'ATTENTION_GEOMETRY')
 def test_determinism(self):self.assertEqual(self.compile(),self.compile())
if __name__=='__main__':unittest.main(verbosity=2)
